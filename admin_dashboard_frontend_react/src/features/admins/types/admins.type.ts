import type { Department } from "@/features/department"
import type { RoleType } from "@/features/roles"
import type { ScopeType } from "@/features/scopes"

export interface Admin {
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
    is_system: boolean
    is_protected: boolean
}

export interface AssignAdminRole {
    admin_id: number
    role_id: number
}

export interface AddAdmin {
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

export interface EditAdmin {
    id: number
    name: string
    email: string
    department_id: number | null
    scope_id: number | null
    is_headquarter: boolean
    is_active: boolean
    is_protected: boolean
}



export interface PaginationAdmin {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: Admin[]
}

export interface ResponsePaginationAdmins {
    status: number
    message: string
    data: PaginationAdmin
}

export interface ResponseAdmin {
    status: number
    message: string
    data: Admin
}

export interface ResponseDeleteAdmin {
    status: number
    message: string
    data: number
}