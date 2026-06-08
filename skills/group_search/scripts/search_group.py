"""Group search skill handler - search projects, users, or files."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

async def handler(ctx=None, group_id: str = "", keyword: str = "", search_type: str = "project", **kw) -> dict:
    if not keyword:
        return {"success": False, "error": "请提供搜索关键词"}

    import aiosqlite
    from config.settings import settings
    db = await aiosqlite.connect(settings.database_path)
    db.row_factory = aiosqlite.Row
    try:
        if search_type == "project":
            cur = await db.execute(
                "SELECT name,tagline,industry,region,stage,amount FROM projects WHERE status='approved' AND (name LIKE ? OR tagline LIKE ? OR description LIKE ?) LIMIT 10",
                (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"))
            results = [dict(r) for r in await cur.fetchall()]
        elif search_type == "user":
            cur = await db.execute(
                "SELECT username,nickname,bio,title,role FROM users WHERE status='active' AND (nickname LIKE ? OR username LIKE ?) LIMIT 10",
                (f"%{keyword}%", f"%{keyword}%"))
            results = [dict(r) for r in await cur.fetchall()]
        elif search_type == "file":
            cur = await db.execute(
                "SELECT uf.filename,uf.file_size,uf.file_type,sf.name as folder_name FROM user_files uf LEFT JOIN space_folders sf ON uf.folder_id=sf.id WHERE (sf.is_public=1 OR sf.allow_ai=1) AND uf.filename LIKE ? LIMIT 10",
                (f"%{keyword}%",))
            results = [dict(r) for r in await cur.fetchall()]
        else:
            results = []

        return {"success": True, "search_type": search_type, "keyword": keyword, "results": results, "count": len(results)}
    finally:
        await db.close()
