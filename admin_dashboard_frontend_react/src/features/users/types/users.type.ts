import type { Department } from "@/features/department"
import type { RoleType } from "@/features/roles"
import type { ScopeType } from "@/features/scopes"

export interface User {
    id: number
    name: string
    username: string
    email: string
    department_id: number | null
    scope_id: number | null
    department: Department | null
    scope: ScopeType | null
    roles: RoleType[]
    is_headquarter: boolean
    is_active: boolean
    is_protected: boolean
}

export interface AssignUserRole {
    user_id: number
    role_id: number
}

export interface AddUser {
    name: string
    username: string
    email: string
    password: string
    scope_id: number | null
    department_id: number | null
    is_headquarter: boolean
    is_active: boolean
    is_protected: boolean
}

export interface EditUser {
    id: number
    name: string
    email: string
    department_id: number | null
    scope_id: number | null
    is_headquarter: boolean
    is_active: boolean
    is_protected: boolean
}

export interface PaginationUser {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: User[]
}

export interface ResponsePaginationUsers {
    status: number
    message: string
    data: PaginationUser
}

export interface ResponseUser {
    status: number
    message: string
    data: User
}

export interface ResponseDeleteUser {
    status: number
    message: string
    data: number
}