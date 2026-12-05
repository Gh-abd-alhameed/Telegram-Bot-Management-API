
import type { RoleType } from "@/features/roles"

export interface ApiKeyOwner {
    id: number
    name: string
    username: string
}
export interface ApiKey {
    id: number
    user_id: number
    name: string
    is_active: boolean
    expires_at: Date | null
    created_at: Date
    is_protected: boolean
    user: ApiKeyOwner | null
    roles: RoleType[]
}

export interface AssignRoleKey {
    api_key_id: number
    api_key_role_id: number
}

export interface AddApiKey {
    user_id: number | null
    name: string
    expiry: "7d" | "1m" | "6m" | "1y" | "never"
}
export interface ResponseShowKey {
    id: number
    user_id: number
    name: string
    is_active: boolean
    expires_at: Date | null
    created_at: Date
    is_protected: boolean
    roles: RoleType[]
    key: string
}

export interface ResponseAddApiKey {
    status: number
    message: string
    data: ResponseShowKey
}


export interface PaginationApiKeys {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: ApiKey[]
}

export interface ResponsePaginationApiKeys {
    status: number
    message: string
    data: PaginationApiKeys
}

export interface ResponseApiKey {
    status: number
    message: string
    data: ApiKey
}

export interface ResponseDeleteApiKey {
    status: number
    message: string
    data: number
}