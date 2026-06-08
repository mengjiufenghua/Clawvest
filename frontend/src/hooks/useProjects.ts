import { useState, useEffect, useCallback } from 'react'
import { listProjects, ProjectCard, ProjectFilters } from '../api/projects'

export function useProjects(userId?: string) {
  const [projects, setProjects] = useState<ProjectCard[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState<ProjectFilters>({ sort: 'newest' })
  const [page, setPage] = useState(1)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const data = await listProjects({ ...filters, page, page_size: 12, user_id: userId || '' })
      setProjects(data.items)
      setTotal(data.total)
    } finally {
      setLoading(false)
    }
  }, [filters, page, userId])

  useEffect(() => { load() }, [load])

  return { projects, total, loading, filters, setFilters, page, setPage, reload: load }
}
