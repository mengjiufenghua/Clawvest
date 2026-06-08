import client from './client'

export interface ProjectCard {
  id: string
  name: string
  tagline: string
  industry: string
  region: string
  stage: string
  amount: number
  favorite_count: number
  comment_count: number
  created_at: string
}

export interface ProjectDetail {
  id: string
  owner_id: string
  name: string
  tagline: string
  industry: string
  region: string
  stage: string
  amount: number
  description: string
  bp_summary: string | null
  team_info: string
  product_info: string
  market_info: string
  funding_purpose: string
  status: string
  view_count: number
  favorite_count: number
  comment_count: number
  created_at: string
  updated_at: string
}

export interface ProjectFilters {
  industry?: string
  region?: string
  stage?: string
  amount_min?: number
  amount_max?: number
  keyword?: string
  sort?: string
  page?: number
  page_size?: number
  user_id?: string
}

export async function listProjects(filters: ProjectFilters) {
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== undefined && v !== '') params.set(k, String(v))
  })
  const { data } = await client.get(`/projects?${params}`)
  return data
}

export async function getProject(id: string) {
  const { data } = await client.get(`/projects/${id}`)
  return data
}

export async function createProject(project: Record<string, any>) {
  const { data } = await client.post('/projects', project)
  return data
}

export async function updateProject(id: string, project: Record<string, any>) {
  const { data } = await client.put(`/projects/${id}`, project)
  return data
}

export async function submitProject(id: string) {
  const { data } = await client.put(`/projects/${id}/submit`)
  return data
}

export async function getMyProjects() {
  const { data } = await client.get('/projects/mine')
  return data
}

export async function uploadBP(file: File) {
  const form = new FormData()
  form.append('file', file)
  const { data } = await client.post('/files/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}
