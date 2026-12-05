
import { ENDPOINTS } from "@/services/endpoints"
import type { ResponsePaginationApiKeyRoles, ResponseApiKeyRoleWithPermissions, RequestEditApiKeyRole, RequestAddApiKeyRole, ResponseApiKeyRole, ResponseDeleteApiKeyRole, AssignApiKeyPermission, ResponseApiKeyRolePermissions } from "@/features/api_key_role"


export const fetchApiKeyRolesApi = async (page: number, limit: number, token: string): Promise<ResponsePaginationApiKeyRoles> => {
    try {
        const responce = await fetch(ENDPOINTS.API_KEY_ROLE.ALL + `?page=${page}&limit=${Number(limit)}`, {
            method: "GET",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            }
        })
        if (!responce.ok) {
            const errorData = await responce.json().catch(() => ({}))
            const error = new Error() as any
            error.status = errorData.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return responce.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const fetchApiKeyRoleApi = async (id: number, token: string): Promise<ResponseApiKeyRoleWithPermissions> => {
    try {
        const responce = await fetch(ENDPOINTS.API_KEY_ROLE.ALL + `/${id}`, {
            method: "GET",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
        })
        if (!responce.ok) {
            const errorData = await responce.json().catch(() => ({}))
            const error = new Error() as any
            error.status = errorData.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return responce.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const addApiKeyRoleApi = async (data: RequestAddApiKeyRole, token: string): Promise<ResponseApiKeyRole> => {
    try {
        const responce = await fetch(ENDPOINTS.API_KEY_ROLE.ALL, {
            method: "POST",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify(data)
        })
        if (!responce.ok) {
            const errorData = await responce.json().catch(() => ({}))
            const error = new Error() as any
            error.status = errorData.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return responce.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const editApiKeyRoleApi = async (data: RequestEditApiKeyRole, token: string): Promise<ResponseApiKeyRole> => {
    try {
        const responce = await fetch(ENDPOINTS.API_KEY_ROLE.ALL, {
            method: "PUT",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify(data)
        })
        if (!responce.ok) {
            const errorData = await responce.json().catch(() => ({}))
            const error = new Error() as any
            error.status = errorData.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return responce.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const deleteApiKeyRoleApi = async (id: number, token: string): Promise<ResponseDeleteApiKeyRole> => {
    try {
        const responce = await fetch(ENDPOINTS.API_KEY_ROLE.ALL + `/${id}`, {
            method: "DELETE",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
        })
        if (!responce.ok) {
            const errorData = await responce.json().catch(() => ({}))
            const error: any = new Error()
            error.status = errorData.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""

            throw error
        }
        return responce.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}


export const assignApiKeyRolePermissionApi = async (data: AssignApiKeyPermission, token: string): Promise<ResponseApiKeyRolePermissions> => {
    try {
        const responce = await fetch(ENDPOINTS.API_KEY_ROLE_PERMISSIONS.ALL + `/assign`, {
            method: "POST",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify(data)
        })
        if (!responce.ok) {
            const errorData = await responce.json().catch(() => ({}))
            const error: any = new Error()
            error.status = errorData.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""

            throw error
        }
        return responce.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const deleteApiKeyRolePermissionApi = async (perm_id: number, role_id: number, token: string): Promise<ResponseApiKeyRolePermissions> => {
    try {
        const responce = await fetch(ENDPOINTS.API_KEY_ROLE_PERMISSIONS.ALL + `/role/${role_id}/perm/${perm_id}`, {
            method: "DELETE",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
        })
        if (!responce.ok) {
            const errorData = await responce.json().catch(() => ({}))
            const error: any = new Error()
            error.status = errorData.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""

            throw error
        }
        return responce.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}