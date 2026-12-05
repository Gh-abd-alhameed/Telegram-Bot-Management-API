import type { Department } from "@/features/department";
import type { RoleType } from "@/features/roles";
import type { ScopeType } from "@/features/scopes";



export interface LoginCredentials {
    username: string; // أو username حسب متطلبات الـ API
    password: string;
}

export interface UserInfo {
    id: number
    name: string
    username: string
    email: string
    scope: ScopeType | null
    department: Department | null
    roles: RoleType[]
    is_headquarter: boolean
    is_active: boolean
}

export interface AuthResponse {
    message: string
    status: number
    data: {
        access_token: string
        refresh_token: string
        token_type: string
        expires_in: number
        user: UserInfo
    }
}
export interface MeData {
    auth_type: string
    user: UserInfo
}
export interface ResponseAuthME {
    message: string
    status: number
    data: MeData
}

export interface EditAccountPassword {
    id: number,
    old_password: string
    new_password: string,
    confirm_password: string
}

export interface ResponseChangeAccountPassword {
    message: string
    status: number
    data: number
}


export interface ResponsePermissions {
    message: string
    status: number
    data: string[]
}