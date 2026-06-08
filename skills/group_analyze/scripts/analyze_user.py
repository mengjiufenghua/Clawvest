"""Analyze user skill handler - fetches user profile, projects, and space files."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

async def handler(ctx=None, group_id: str = "", target_nickname: str = "", **kw) -> dict:
    if not target_nickname:
        return {"success": False, "error": "请指定要分析的用户昵称"}

    import aiosqlite
    from config.settings import settings
    db = await aiosqlite.connect(settings.database_path)
    db.row_factory = aiosqlite.Row
    try:
        # Find user
        cur = await db.execute(
            "SELECT id,username,nickname,bio,title,role FROM users WHERE nickname LIKE ? OR username LIKE ? LIMIT 1",
            (f"%{target_nickname}%", f"%{target_nickname}%"))
        u = await cur.fetchone()
        if not u:
            return {"success": False, "error": f"未找到用户 {target_nickname}"}
        user = dict(u)

        # Projects
        pcur = await db.execute(
            "SELECT name,tagline,industry,stage,amount,status FROM projects WHERE owner_id=? AND status='approved' LIMIT 10",
            (user["id"],))
        projects = [dict(r) for r in await pcur.fetchall()]

        # Space folders
        fcur = await db.execute(
            "SELECT sf.id, sf.name, sf.is_public, sf.user_id, sf.created_at, COUNT(uf.id) as cnt FROM space_folders sf LEFT JOIN user_files uf ON sf.id=uf.folder_id WHERE sf.user_id=? AND (sf.is_public=1 OR sf.allow_ai=1) GROUP BY sf.id",
            (user["id"],))
        folders = [dict(r) for r in await fcur.fetchall()]

        result = {
            "success": True,
            "user": user,
            "projects": projects,
            "folders": folders,
            "project_count": len(projects),
            "folder_count": len(folders),
        }
        return result
    finally:
        await db.close()
