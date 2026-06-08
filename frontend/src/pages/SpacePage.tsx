import { useState, useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import client from '../api/client'

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes}B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)}KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)}MB`
}

export default function SpacePage() {
  const [tab, setTab] = useState<'files' | 'folders'>('files')
  const [files, setFiles] = useState<any[]>([])
  const [folders, setFolders] = useState<any[]>([])
  const [folderFiles, setFolderFiles] = useState<any[]>([])
  const [currentFolder, setCurrentFolder] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [newFolderName, setNewFolderName] = useState('')
  const [showNewFolder, setShowNewFolder] = useState(false)
  const [showMovePicker, setShowMovePicker] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  const loadAll = async () => {
    setLoading(true)
    const fRes = await client.get('/space', { params: { page_size: 200 } })
    setFiles(fRes.data.items)
    const dRes = await client.get('/space/folders')
    setFolders(dRes.data.items)
    setLoading(false)
  }

  useEffect(() => { loadAll() }, [])

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]; if (!file) return
    setUploading(true)
    try {
      const form = new FormData(); form.append('file', file)
      await client.post('/space/upload', form, { headers: { 'Content-Type': 'multipart/form-data' } })
      await loadAll()
    } finally { setUploading(false); if (fileRef.current) fileRef.current.value = '' }
  }

  const handleDeleteFile = async (id: string) => {
    if (!confirm('删除此文件？')) return
    await client.delete(`/space/${id}`)
    if (currentFolder) {
      setFolderFiles(prev => prev.filter(f => f.id !== id))
    }
    await loadAll()
  }

  const handleCreateFolder = async () => {
    if (!newFolderName.trim()) return
    await client.post('/space/folders', { name: newFolderName })
    setNewFolderName('')
    setShowNewFolder(false)
    await loadAll()
  }

  const handleDeleteFolder = async (fid: string) => {
    if (!confirm('删除文件夹？文件会移回根目录')) return
    await client.delete(`/space/folders/${fid}`)
    await loadAll()
  }

  const handleTogglePublic = async (fid: string, current: number) => {
    await client.put(`/space/folders/${fid}`, { is_public: current ? 0 : 1 })
    await loadAll()
  }

  const handleMoveFile = async (fileId: string, folderId: string | null) => {
    await client.put(`/space/files/${fileId}/move`, { folder_id: folderId })
    setShowMovePicker(null)
    if (currentFolder) {
      setFolderFiles(prev => prev.filter(f => f.id !== fileId))
    } else {
      setFiles(prev => prev.filter(f => f.id !== fileId))
    }
    await loadAll()
  }

  const openFolder = async (folder: any) => {
    setCurrentFolder(folder)
    const res = await client.get('/space', { params: { folder_id: folder.id, page_size: 200 } })
    setFolderFiles(res.data.items)
  }

  if (currentFolder) {
    return (
      <div>
        <button onClick={() => { setCurrentFolder(null); loadAll() }} className="text-primary-500 text-sm mb-4 hover:underline">
          ← 返回空间
        </button>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-gray-800">📁 {currentFolder.name}
            {currentFolder.is_public ? <span className="ml-2 text-xs bg-green-100 text-green-600 px-2 py-0.5 rounded">🌐 公开</span> : <span className="ml-2 text-xs bg-gray-100 text-gray-500 px-2 py-0.5 rounded">🔒 私密</span>}
          </h2>
          <div className="flex gap-2">
            <button onClick={() => handleTogglePublic(currentFolder.id, currentFolder.is_public)}
              className="text-xs px-3 py-1.5 bg-gray-100 rounded-lg hover:bg-gray-200">
              {currentFolder.is_public ? '设为私密' : '设为公开'}
            </button>
          </div>
        </div>
        <input ref={fileRef} type="file" onChange={async (e) => {
          const file = e.target.files?.[0]; if (!file) return
          setUploading(true)
          try {
            const form = new FormData(); form.append('file', file)
            const res = await client.post('/space/upload', form, { headers: { 'Content-Type': 'multipart/form-data' } })
            await client.put(`/space/files/${res.data.id}/move`, { folder_id: currentFolder.id })
            openFolder(currentFolder)
          } finally { setUploading(false); if (fileRef.current) fileRef.current.value = '' }
        }} className="hidden" />
        <button onClick={() => fileRef.current?.click()} className="bg-primary-500 text-white px-3 py-1.5 rounded-lg text-sm">上传到文件夹</button>
        {folderFiles.length === 0 ? (
          <div className="text-center py-12 text-gray-400">文件夹为空</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 mt-4">
            {folderFiles.map((f: any) => (
              <div key={f.id} className="bg-white rounded-xl p-3 shadow-sm border flex items-center justify-between group">
                <span className="text-sm truncate flex-1">📄 {f.filename}</span>
                <button onClick={() => handleDeleteFile(f.id)} className="text-gray-400 hover:text-red-500 opacity-0 group-hover:opacity-100 ml-2">🗑</button>
              </div>
            ))}
          </div>
        )}
      </div>
    )
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-800">📁 我的空间</h2>
        <div className="flex gap-2">
          <button onClick={() => setShowNewFolder(!showNewFolder)}
            className="bg-gray-100 text-gray-700 px-3 py-2 rounded-lg text-sm hover:bg-gray-200">
            + 新建文件夹
          </button>
          <input ref={fileRef} type="file" onChange={handleUpload} className="hidden" />
          <button onClick={() => fileRef.current?.click()} disabled={uploading}
            className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm hover:bg-primary-600 disabled:opacity-50">
            {uploading ? '...' : '📤 上传'}
          </button>
        </div>
      </div>

      {showNewFolder && (
        <div className="bg-white rounded-xl p-4 shadow-sm mb-4 flex gap-2">
          <input value={newFolderName} onChange={e => setNewFolderName(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter') handleCreateFolder() }}
            placeholder="文件夹名称" className="flex-1 border rounded-lg px-3 py-2 text-sm outline-none" />
          <button onClick={handleCreateFolder} className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm">创建</button>
        </div>
      )}

      {loading ? <div className="text-center py-12 text-gray-400">加载中...</div> : (
        <>
          {/* Folders */}
          {folders.length > 0 && (
            <div className="mb-6">
              <h3 className="text-sm font-bold text-gray-600 mb-3">📂 文件夹</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {folders.map((f: any) => (
                  <div key={f.id} className="bg-white rounded-xl p-4 shadow-sm border hover:border-primary-200 group cursor-pointer"
                    onClick={() => openFolder(f)}>
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xl">📁</span>
                      <span className="font-medium text-gray-800 text-sm">{f.name}</span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-gray-400">
                      <span>{f.file_count} 个文件</span>
                      <span>{f.is_public ? '🌐' : '🔒'}</span>
                    </div>
                    <div className="flex gap-2 mt-2 opacity-0 group-hover:opacity-100">
                      <button onClick={e => { e.stopPropagation(); handleTogglePublic(f.id, f.is_public) }}
                        className="text-xs text-primary-500">{f.is_public ? '设为私密' : '设为公开'}</button>
                      <button onClick={e => { e.stopPropagation(); handleDeleteFolder(f.id) }}
                        className="text-xs text-red-400">删除</button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Root files */}
          <h3 className="text-sm font-bold text-gray-600 mb-3">📄 文件</h3>
          {files.filter(f => !f.folder_id).length === 0 ? (
            <div className="text-center py-8 text-gray-400">暂无文件</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {files.filter(f => !f.folder_id).map((f: any) => (
                <div key={f.id} className="bg-white rounded-xl p-4 shadow-sm border hover:border-primary-200 group relative">
                  <div className="flex items-center gap-2">
                    <span className="text-2xl">📄</span>
                    <div className="flex-1 min-w-0">
                      <div className="text-sm text-gray-800 font-medium truncate">{f.filename}</div>
                      <div className="text-xs text-gray-400">{formatSize(f.file_size)} · {f.created_at?.slice(0, 10)}</div>
                    </div>
                  </div>
                  <div className="flex gap-2 mt-2 opacity-0 group-hover:opacity-100">
                    <button onClick={() => setShowMovePicker(showMovePicker === f.id ? null : f.id)}
                      className="text-xs text-primary-500">移动到...</button>
                    <button onClick={() => handleDeleteFile(f.id)}
                      className="text-xs text-red-400">删除</button>
                  </div>
                  {showMovePicker === f.id && (
                    <div className="mt-2 border-t pt-2 space-y-1 max-h-32 overflow-y-auto">
                      <button onClick={() => handleMoveFile(f.id, null)}
                        className="block w-full text-left text-xs text-gray-500 hover:text-primary-500 py-1">
                        📁 根目录
                      </button>
                      {folders.map(fd => (
                        <button key={fd.id} onClick={() => handleMoveFile(f.id, fd.id)}
                          className="block w-full text-left text-xs text-gray-600 hover:text-primary-500 py-1">
                          📁 {fd.name}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
