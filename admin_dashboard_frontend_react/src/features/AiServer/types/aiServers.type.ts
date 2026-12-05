import type { AiModel } from "@/features/AiModels"


export interface AiServer {
    id: number
    name: string
    provider_type: string
    base_url: string
    api_key: string | null
    is_active: boolean
    timeout_seconds: number
    priority: number
    is_protected: boolean
    models: AiModel[] | null
}

export interface AddAiServer {
    name: string
    provider_type: string
    base_url: string
    api_key: string
    is_active: boolean
    timeout_seconds: number
    priority: number
    is_protected: boolean
}

export interface EditAiServer {
    id: number
    name: string
    provider_type: string
    base_url: string
    is_active: boolean
    timeout_seconds: number
    priority: number
    is_protected: boolean
}

export interface EditAiServerApiKey {
    id: number
    api_key: string
}

export interface PaginationAiServers {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: AiServer[]
}

export interface ResponsePaginationAiServers {
    status: number
    message: string
    data: PaginationAiServers
}

export interface ResponseAiServer {
    status: number
    message: string
    data: AiServer
}

export interface ResponseDeleteAiServer {
    status: number
    message: string
    data: number
}