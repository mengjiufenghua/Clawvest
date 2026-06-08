CREATE TABLE IF NOT EXISTS agent_memories (
    id              TEXT PRIMARY KEY,
    agent_id        TEXT NOT NULL REFERENCES group_agents(id) ON DELETE CASCADE,
    mem_key         TEXT NOT NULL,
    mem_value       TEXT DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (datetime('now')), partition_type TEXT NOT NULL DEFAULT 'public' CHECK(partition_type IN ('public','authorized')), source_folder_id TEXT,
    UNIQUE(agent_id, mem_key)
);

CREATE TABLE IF NOT EXISTS agent_permissions (
    agent_id        TEXT PRIMARY KEY REFERENCES group_agents(id) ON DELETE CASCADE,
    can_kick        INTEGER NOT NULL DEFAULT 0,
    can_invite      INTEGER NOT NULL DEFAULT 0,
    can_search      INTEGER NOT NULL DEFAULT 1,
    can_analyze     INTEGER NOT NULL DEFAULT 1,
    can_manage_space INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS chat_groups (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    description     TEXT DEFAULT '',
    owner_id        TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    openclaw_enabled INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id            TEXT PRIMARY KEY,
    session_id    TEXT NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role          TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
    content       TEXT NOT NULL DEFAULT '',
    content_type  TEXT NOT NULL DEFAULT 'text' CHECK(content_type IN ('text', 'project_cards', 'bp_summary', 'form_prompt')),
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS chat_sessions (
    id             TEXT PRIMARY KEY,
    user_id        TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    channel        TEXT NOT NULL DEFAULT 'web' CHECK(channel IN ('web', 'feishu')),
    feishu_chat_id TEXT,
    user_role      TEXT NOT NULL DEFAULT '' CHECK(user_role IN ('investor', 'founder', 'admin', '')),
    context_json   TEXT NOT NULL DEFAULT '{}',
    status         TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'closed')),
    created_at     TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS comments (
    id               TEXT PRIMARY KEY,
    user_id          TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id       TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    rating           INTEGER NOT NULL DEFAULT 0 CHECK(rating >= 0 AND rating <= 5),
    content          TEXT NOT NULL DEFAULT '',
    edit_history_json TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at       TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS favorites (
    id         TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, project_id)
);

CREATE TABLE IF NOT EXISTS friend_requests (
    id          TEXT PRIMARY KEY,
    from_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    to_user_id  TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message     TEXT DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','rejected')),
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS friendships (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    friend_id   TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, friend_id)
);

CREATE TABLE IF NOT EXISTS group_agents (
    id              TEXT PRIMARY KEY,
    group_id        TEXT NOT NULL REFERENCES chat_groups(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    system_prompt   TEXT DEFAULT '',
    model           TEXT DEFAULT '',
    created_by      TEXT NOT NULL REFERENCES users(id),
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
, lifecycle TEXT NOT NULL DEFAULT 'active' CHECK(lifecycle IN ('creating','active','paused','archived')));

CREATE TABLE IF NOT EXISTS group_members (
    id          TEXT PRIMARY KEY,
    group_id    TEXT NOT NULL REFERENCES chat_groups(id) ON DELETE CASCADE,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role        TEXT NOT NULL DEFAULT 'member' CHECK(role IN ('owner','admin','member')),
    folder_settings TEXT NOT NULL DEFAULT '{"allowed_folder_ids": []}',
    joined_at   TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(group_id, user_id)
);

CREATE TABLE IF NOT EXISTS group_messages (
    id              TEXT PRIMARY KEY,
    group_id        TEXT NOT NULL REFERENCES chat_groups(id) ON DELETE CASCADE,
    sender_id       TEXT REFERENCES users(id) ON DELETE SET NULL,
    content         TEXT NOT NULL DEFAULT '',
    content_type    TEXT DEFAULT 'text' CHECK(content_type IN ('text','system','card')),
    mentioned_users TEXT DEFAULT '[]',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS installed_skills (
    id          TEXT PRIMARY KEY,
    skill_id    TEXT NOT NULL,
    user_id     TEXT NOT NULL DEFAULT '',
    name        TEXT NOT NULL,
    description TEXT DEFAULT '',
    category    TEXT DEFAULT '',
    author      TEXT DEFAULT '',
    version     TEXT DEFAULT '',
    icon        TEXT DEFAULT '📦',
    scope       TEXT NOT NULL DEFAULT 'all' CHECK(scope IN ('personal','group','all')),
    enabled     INTEGER NOT NULL DEFAULT 1,
    installed_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(skill_id, user_id)
);

CREATE TABLE IF NOT EXISTS notifications (
    id         TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type       TEXT NOT NULL CHECK(type IN ('comment', 'favorite', 'status_change', 'bp_update', 'system')),
    title      TEXT NOT NULL DEFAULT '',
    content    TEXT NOT NULL DEFAULT '',
    link_url   TEXT,
    is_read    INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS projects (
    id              TEXT PRIMARY KEY,
    owner_id        TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            TEXT NOT NULL DEFAULT '',
    tagline         TEXT NOT NULL DEFAULT '',
    industry        TEXT NOT NULL DEFAULT '',
    region          TEXT NOT NULL DEFAULT '',
    stage           TEXT NOT NULL DEFAULT '',
    amount          INTEGER NOT NULL DEFAULT 0,
    description     TEXT NOT NULL DEFAULT '',
    bp_file_path    TEXT,
    bp_summary      TEXT,
    bp_fields_json  TEXT,
    team_info       TEXT NOT NULL DEFAULT '',
    product_info    TEXT NOT NULL DEFAULT '',
    market_info     TEXT NOT NULL DEFAULT '',
    funding_purpose TEXT NOT NULL DEFAULT '',
    status          TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft', 'pending', 'approved', 'rejected', 'hidden')),
    view_count      INTEGER NOT NULL DEFAULT 0,
    favorite_count  INTEGER NOT NULL DEFAULT 0,
    comment_count   INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE VIRTUAL TABLE IF NOT EXISTS projects_fts USING fts5(
    name,
    tagline,
    description,
    team_info,
    product_info,
    market_info,
    content='projects',
    content_rowid='rowid'
);

CREATE TABLE IF NOT EXISTS 'projects_fts_config'(k PRIMARY KEY, v) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS 'projects_fts_data'(id INTEGER PRIMARY KEY, block BLOB);

CREATE TABLE IF NOT EXISTS 'projects_fts_docsize'(id INTEGER PRIMARY KEY, sz BLOB);

CREATE TABLE IF NOT EXISTS 'projects_fts_idx'(segid, term, pgno, PRIMARY KEY(segid, term)) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS space_folders (
    id         TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    is_public  INTEGER NOT NULL DEFAULT 0,
    allow_ai   INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS user_files (
    id         TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename   TEXT NOT NULL,
    file_path  TEXT NOT NULL,
    file_size  INTEGER NOT NULL DEFAULT 0,
    file_type  TEXT NOT NULL DEFAULT '',
    folder_id  TEXT REFERENCES space_folders(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS users (
    id           TEXT PRIMARY KEY,
    username     TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    nickname     TEXT NOT NULL DEFAULT '',
    avatar_url   TEXT NOT NULL DEFAULT '',
    role         TEXT NOT NULL DEFAULT '' CHECK(role IN ('investor', 'founder', 'admin', '')),
    bio          TEXT NOT NULL DEFAULT '',
    title        TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'disabled')),
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_projects_owner ON projects(owner_id);

CREATE INDEX idx_projects_status ON projects(status);

CREATE INDEX idx_projects_industry ON projects(industry);

CREATE INDEX idx_projects_region ON projects(region);

CREATE INDEX idx_projects_stage ON projects(stage);

CREATE INDEX idx_projects_created ON projects(created_at DESC);

CREATE INDEX idx_projects_favorites ON projects(favorite_count DESC);

CREATE INDEX idx_favorites_user ON favorites(user_id);

CREATE INDEX idx_favorites_project ON favorites(project_id);

CREATE INDEX idx_comments_project ON comments(project_id);

CREATE INDEX idx_comments_user ON comments(user_id);

CREATE INDEX idx_notifications_user ON notifications(user_id);

CREATE INDEX idx_notifications_unread ON notifications(user_id, is_read);

CREATE INDEX idx_notifications_created ON notifications(created_at);

CREATE INDEX idx_user_files_user ON user_files(user_id);

CREATE INDEX idx_chat_sessions_user ON chat_sessions(user_id);

CREATE INDEX idx_chat_messages_session ON chat_messages(session_id, created_at);

CREATE INDEX idx_fr_to ON friend_requests(to_user_id, status);

CREATE INDEX idx_fr_from ON friend_requests(from_user_id, status);

CREATE INDEX idx_friendships_user ON friendships(user_id);

CREATE INDEX idx_gm_user ON group_members(user_id);

CREATE INDEX idx_gm_group ON group_members(group_id);

CREATE INDEX idx_gmsg_group ON group_messages(group_id, created_at);

CREATE INDEX idx_sf_user ON space_folders(user_id);

CREATE INDEX idx_ga_group ON group_agents(group_id);

CREATE INDEX idx_am_agent ON agent_memories(agent_id);

CREATE INDEX idx_is_enabled ON installed_skills(enabled);
