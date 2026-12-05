

export interface AiModel {
    id: number
    model_identifier: string
    backend_model_name: string
    server_id: number
    server_name: string
    model_capability: "chat" | "embeddings" | "both"
    max_context_tokens: number
    owned_by: string
    is_enabled: boolean
    is_protected: boolean
}

export interface AddAiModel {
    model_identifier: string
    backend_model_name: string
    server_id: number
    model_capability: "chat" | "embeddings" | "both"
    max_context_tokens: number
    owned_by: string
    is_enabled: boolean
    is_protected: boolean
}

export interface EditAiModel {
    id: number
    model_identifier: string
    backend_model_name: string
    server_id: number
    model_capability: "chat" | "embeddings" | "both"
    max_context_tokens: number
    owned_by: string
    is_enabled: boolean
    is_protected: boolean
}


export interface PaginationAiModels {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: AiModel[]
}

export interface ResponsePaginationAiModels {
    status: number
    message: string
    data: PaginationAiModels
}

export interface ResponseAiModel {
    status: number
    message: string
    data: AiModel
}

export interface ResponseDeleteAiModel {
    status: number
    message: string
    data: number
}