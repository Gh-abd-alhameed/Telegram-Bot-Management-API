import type { Admin } from "@/features/admins"
import type { Category } from "@/features/categories"
import type { Department } from "@/features/department"
import type { ScopeType } from "@/features/scopes"
import type { User } from "@/features/users"

export interface AIDatasets {
    id: number
    data_source_type: string
    source: string
    source_url_or_path: string
    title: string
    content: string
    doc_type: string
    year: number
    page: number
    chunk_index: number
    parent_document_id: number | null
    user_id: number | null
    admin_id: number | null
    scope_id: number
    department_id: number | null
    department_ids: number[]
    scope_ids: number[]
    is_verified_for_training: boolean
    quality_score: number
    is_protected: boolean
    processing_status: number
    user: User | null
    admin: Admin | null
    scope: ScopeType | null
    department: Department | null
    categories: Category
}

export interface ChunkInput {
    title: string
    content: string
    page: number | null
    chunk_index: number
    parent_document_id: number | null
    quality_score: number | null
    is_verified_for_training: boolean
}

export interface AddAIDataset {
    source: string
    source_url_or_path: string | null
    data_source_type: string
    doc_type: string
    scope_id: number | null
    department_id: number | null
    scope_ids: number[]
    department_ids: number[]
    is_protected: boolean
    year: number | null
    chunks: ChunkInput[]
}

export interface EditAIDataset {
    id: number | null
    data_source_type: string
    source: string
    source_url_or_path: string
    title: string
    content: string
    doc_type: string
    scope_id: number | null
    department_id: number | null
    department_ids: number[] | null
    scope_ids: number[] | null
    year: number | null
    page: number
    chunk_index: number
    is_verified_for_training: boolean
    quality_score: number
    is_protected: boolean | null
}

export interface PaginationAIDatasets {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: AIDatasets[]
}

export interface ResponsePaginationAIDatasets {
    status: number
    message: string
    data: PaginationAIDatasets
}

export interface ResponseAIDataset {
    status: number
    message: string
    data: AIDatasets
}

export interface ResponseDeleteAIDataset {
    status: number
    message: string
    data: number
}
export interface ResponseCategoryAssignAIDataset {
    status: number
    message: string
    data: number
}


export interface AssignCategoryAIDataset {
    dataset_id: number
    category_id: number
}