import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  searchUsers, sendFriendRequest, getFriendRequests, acceptRequest,
  rejectRequest, getFriends, removeFriend,
} from '../api/social'
import { useAuthStore } from '../store/authStore'

export default function FriendsPage() {
  const me = useAuthStore((s) => s.user)
  const navigate = useNavigate()
  const [tab, setTab] = useState<'friends' | 'requests' | 'search'>('friends')
  const [friends, setFriends] = useState<any[]>([])
  const [requests, setRequests] = useState<{received: any[], sent: any[]}>({received: [], sent: []})
  const [searchQ, setSearchQ] = useState('')
  const [searchResults, setSearchResults] = useState<any[]>([])
  const [pendingReqs, setPendingReqs] = useState<Set<string>>(new Set())
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getFriends().then((d) => { setFriends(d.items); setLoading(false) })
    getFriendRequests().then((d) => setRequests(d))
  }, [])

  // Auto-search when entering search tab (show all users)
  useEffect(() => {
    if (tab === 'search') handleSearch()
  }, [tab])

  const handleSearch = async () => {
    const d = await searchUsers(searchQ)
    setSearchResults(d.items.filter((u: any) =>
      u.id !== me?.id && !friends.find((f: any) => f.friend_id === u.id)
    ))
  }

  const handleSendRequest = async (uid: string) => {
    await sendFriendRequest(uid)
    setPendingReqs((prev) => new Set(prev).add(uid))
  }

  const handleAccept = async (rid: string) => {
    await acceptRequest(rid)
    setRequests((prev) => ({...prev, received: prev.received.filter((r) => r.id !== rid)}))
    getFriends().then((d) => setFriends(d.items))
  }

  const handleReject = async (rid: string) => {
    await rejectRequest(rid)
    setRequests((prev) => ({...prev, received: prev.received.filter((r) => r.id !== rid)}))
  }

  const handleRemove = async (fid: string) => {
    if (!confirm('确定删除该好友？')) return
    await removeFriend(fid)
    setFriends((prev) => prev.filter((f) => f.friend_id !== fid))
  }

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">👥 好友</h2>

      <div className="flex gap-3 mb-6">
        {[
          { key: 'friends', label: `我的好友 (${friends.length})` },
          { key: 'requests', label: `申请 (${requests.received.length})` },
          { key: 'search', label: '🔍 搜索用户' },
        ].map((t) => (
          <button key={t.key} onClick={() => setTab(t.key as any)}
            className={`px-4 py-2 rounded-lg text-sm font-medium ${
              tab === t.key ? 'bg-primary-500 text-white' : 'bg-white text-gray-600 border border-gray-200'
            }`}>
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'friends' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {friends.map((f: any) => (
            <div key={f.id} className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 flex items-center justify-between">
              <Link to={`/friends/chat/${f.friend_id}`} className="flex items-center gap-3 flex-1 hover:text-primary-600">
                <div className="w-10 h-10 rounded-full bg-primary-100 flex items-center justify-center text-primary-600 font-bold">
                  {(f.nickname || f.username)[0]}
                </div>
                <div>
                  <div className="font-medium text-gray-800 text-sm">{f.nickname || f.username}</div>
                  <div className="text-xs text-gray-400">{f.title || f.username}</div>
                </div>
              </Link>
              <button onClick={() => handleRemove(f.friend_id)}
                className="text-xs text-gray-400 hover:text-red-500 ml-2">
                删除
              </button>
            </div>
          ))}
          {friends.length === 0 && !loading && (
            <div className="col-span-full text-center py-12 text-gray-400">还没有好友，去搜索添加吧</div>
          )}
        </div>
      )}

      {tab === 'requests' && (
        <div className="space-y-6">
          {requests.received.length === 0 && requests.sent.length === 0 ? (
            <div className="text-center py-12 text-gray-400">没有待处理的申请</div>
          ) : (
            <>
              {requests.received.length > 0 && (
                <div>
                  <h3 className="text-sm font-bold text-gray-600 mb-3">收到的申请</h3>
                  <div className="space-y-3">
                    {requests.received.map((r: any) => (
                      <div key={r.id} className="bg-white rounded-xl p-4 shadow-sm border flex items-center justify-between">
                        <div>
                          <div className="font-medium text-gray-800 text-sm">
                            {r.user_nickname || r.user_username} 申请加你为好友
                          </div>
                          {r.message && <div className="text-xs text-gray-400 mt-1">{r.message}</div>}
                        </div>
                        <div className="flex gap-2">
                          <button onClick={() => handleAccept(r.id)} className="px-3 py-1 bg-primary-500 text-white rounded text-sm">同意</button>
                          <button onClick={() => handleReject(r.id)} className="px-3 py-1 bg-gray-100 text-gray-600 rounded text-sm">拒绝</button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {requests.sent.length > 0 && (
                <div>
                  <h3 className="text-sm font-bold text-gray-600 mb-3">发出的申请</h3>
                  <div className="space-y-3">
                    {requests.sent.map((r: any) => (
                      <div key={r.id} className="bg-white rounded-xl p-4 shadow-sm border flex items-center justify-between">
                        <div>
                          <div className="font-medium text-gray-800 text-sm">
                            你向 {r.user_nickname || r.user_username} 发送了申请
                          </div>
                          {r.message && <div className="text-xs text-gray-400 mt-1">{r.message}</div>}
                        </div>
                        <span className="text-xs text-gray-400">等待中</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {tab === 'search' && (
        <div>
          <div className="flex gap-2 mb-4">
            <input value={searchQ} onChange={(e) => setSearchQ(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter') handleSearch() }}
              placeholder="搜索用户名或昵称..."
              className="flex-1 border border-gray-300 rounded-xl px-4 py-2 text-sm outline-none focus:ring-2 focus:ring-primary-500" />
            <button onClick={handleSearch}
              className="bg-primary-500 text-white px-4 py-2 rounded-xl text-sm hover:bg-primary-600">
              搜索
            </button>
          </div>
          <div className="space-y-3">
            {searchResults.map((u: any) => (
              <div key={u.id} className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 flex items-center justify-between">
                <Link to={`/profile/${u.id}`} className="flex items-center gap-3 flex-1 hover:text-primary-600">
                  <div className="w-10 h-10 rounded-full bg-primary-100 flex items-center justify-center text-primary-600 font-bold">
                    {(u.nickname || u.username)[0]}
                  </div>
                  <div>
                    <div className="font-medium text-gray-800 text-sm">{u.nickname || u.username}</div>
                    <div className="text-xs text-gray-400">{u.title || u.role}</div>
                  </div>
                </Link>
                {pendingReqs.has(u.id) || friends.find((f: any) => f.friend_id === u.id) ? (
                  <span className="px-3 py-1 bg-gray-200 text-gray-400 rounded text-sm">已发送申请</span>
                ) : (
                  <button onClick={() => handleSendRequest(u.id)}
                    className="px-3 py-1 bg-primary-500 text-white rounded text-sm hover:bg-primary-600">
                    添加好友
                  </button>
                )}
              </div>
            ))}
            {searchQ && searchResults.length === 0 && (
              <div className="text-center py-8 text-gray-400">未找到匹配用户</div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
