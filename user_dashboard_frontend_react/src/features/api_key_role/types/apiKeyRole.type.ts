

export interface ApiKeyRole {
    id: number
    role_name: string
    role_key: string
    is_system: boolean
    is_protected: boolean
}


export interface PaginationApiKeyRoles {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: ApiKeyRole[]
}

export interface ResponsePaginationApiKeyRoles {
    status: number
    message: string
    data: PaginationApiKeyRoles
}

