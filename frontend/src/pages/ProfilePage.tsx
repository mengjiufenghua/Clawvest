import { useState, useEffect, useRef } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/authStore'
import { getMyProfile, getUserProfile, updateMyProfile } from '../api/social'
import { sendFriendRequest } from '../api/social'
import client from '../api/client'

export default function ProfilePage() {
  const { id } = useParams<{ id: string }>()
  const myUser = useAuthStore((s) => s.user)
  const navigate = useNavigate()
  const isMe = !id || id === myUser?.id
  const [profile, setProfile] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [editing, setEditing] = useState(false)
  const [nickname, setNickname] = useState('')
  const [bio, setBio] = useState('')
  const [title, setTitle] = useState('')
  const avaRef = useRef<HTMLInputElement>(null)

  const handleAvatarUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]; if (!file) return
    const form = new FormData(); form.append('file', file)
    const res = await client.post('/space/avatar', form, { headers: { 'Content-Type': 'multipart/form-data' } })
    setProfile((prev: any) => ({ ...prev, user: { ...prev.user, avatar_url: res.data.avatar_url } }))
  }

  const load = async () => {
    setLoading(true)
    const d = isMe ? await getMyProfile() : await getUserProfile(id!)
    setProfile(d)
    setNickname(d.user.nickname || '')
    setBio(d.user.bio || '')
    setTitle(d.user.title || '')
    setLoading(false)
  }

  useEffect(() => { load() }, [id, isMe])

  const handleSave = async () => {
    await updateMyProfile({ nickname, bio, title })
    setEditing(false)
    load()
  }

  const handleAddFriend = async () => {
    if (!profile) return
    await sendFriendRequest(profile.user.id)
    setProfile({ ...profile, is_friend: 'pending' })
  }

  if (loading) return <div className="text-center py-12 text-gray-500">加载中...</div>
  if (!profile) return <div className="text-center py-12 text-gray-500">用户不存在</div>

  const { user: u, projects, friend_count, group_count, is_friend } = profile

  return (
    <div className="max-w-4xl mx-auto">
      {/* Header */}
      <div className="bg-white rounded-xl shadow-sm p-6 mb-6">
        <div className="flex items-start gap-4">
          <div className="relative group flex-shrink-0">
            {isMe && <input ref={avaRef} type="file" accept="image/*" onChange={handleAvatarUpload} className="hidden" />}
            <div
              onClick={() => { if (isMe) avaRef.current?.click() }}
              className={`w-20 h-20 rounded-full flex items-center justify-center text-white font-bold text-3xl ${
                u.avatar_url ? 'bg-cover bg-center' : 'bg-gradient-to-br from-primary-400 to-orange-400'
              } ${isMe ? 'cursor-pointer group-hover:opacity-80' : ''}`}
              style={u.avatar_url ? { backgroundImage: `url(${u.avatar_url})` } : undefined}
            >
              {!u.avatar_url && (u.nickname || u.username)[0]}
            </div>
            {isMe && (
              <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 pointer-events-none">
                <span className="text-xs bg-black/60 text-white rounded px-2 py-1">更换头像</span>
              </div>
            )}
          </div>
          <div className="flex-1">
            <div className="flex items-center gap-3 mb-2">
              <h1 className="text-xl font-bold text-gray-800">{u.nickname || u.username}</h1>
              {u.title && <span className="px-2 py-0.5 bg-gray-100 text-gray-600 rounded text-xs">{u.title}</span>}
            </div>
            <p className="text-sm text-gray-400 mb-2">@{u.username}</p>
            {u.bio && <p className="text-sm text-gray-600 mb-3">{u.bio}</p>}
            <div className="flex gap-4 text-sm text-gray-500">
              <span>👥 {friend_count} 好友</span>
              <span>💬 {group_count} 群组</span>
              <span>📊 {projects.length} 项目</span>
            </div>
            {!isMe && (
              <div className="mt-3">
                {is_friend === true ? (
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-green-600">✅ 已是好友</span>
                    <a href={`/friends/chat/${u.id}`}
                      className="bg-primary-500 text-white px-3 py-1 rounded-lg text-sm hover:bg-primary-600"
                      onClick={e => { e.preventDefault(); navigate(`/friends/chat/${u.id}`) }}>
                      💬 发消息
                    </a>
                  </div>
                ) : is_friend === 'pending' ? (
                  <span className="text-sm text-gray-400">⏳ 已发送申请</span>
                ) : (
                  <button onClick={handleAddFriend}
                    className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm hover:bg-primary-600">
                    添加好友
                  </button>
                )}
              </div>
            )}
          </div>
          {isMe && (
            <button onClick={() => setEditing(!editing)}
              className="text-sm text-primary-500 hover:text-primary-600">
              {editing ? '取消' : '编辑资料'}
            </button>
          )}
        </div>

        {editing && (
          <div className="mt-4 pt-4 border-t space-y-3">
            <div>
              <label className="text-xs text-gray-500 mb-1 block">昵称</label>
              <input value={nickname} onChange={(e) => setNickname(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm outline-none" />
            </div>
            <div>
              <label className="text-xs text-gray-500 mb-1 block">职位</label>
              <input value={title} onChange={(e) => setTitle(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm outline-none" />
            </div>
            <div>
              <label className="text-xs text-gray-500 mb-1 block">个人简介</label>
              <textarea value={bio} onChange={(e) => setBio(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm outline-none resize-none" rows={3} />
            </div>
            <button onClick={handleSave}
              className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm hover:bg-primary-600">
              保存
            </button>
          </div>
        )}
      </div>

      {/* Projects */}
      <div className="bg-white rounded-xl shadow-sm p-6">
        <h3 className="font-bold text-gray-800 mb-4">📊 发布的项目 ({projects.length})</h3>
        {projects.length === 0 ? (
          <p className="text-gray-400 text-sm">暂无项目</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {projects.map((p: any) => (
              <Link key={p.id} to={`/project/${p.id}`}
                className="block border border-gray-100 rounded-xl p-3 hover:border-primary-200 transition-all">
                <div className="font-medium text-gray-800 text-sm">{p.name}</div>
                <div className="text-xs text-gray-400 mt-1 line-clamp-1">{p.tagline}</div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
