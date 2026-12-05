import type { ResponseScopes, ScopeType, RequestScope, ResponseScope, ResponseDeleteScope } from "@/features/scopes";
import { ENDPOINTS } from "@/services/endpoints";

export const fetchScopesApi = async (token: string): Promise<ResponseScopes> => {
    try {
        const responce = await fetch(ENDPOINTS.SCOPES.ALL, {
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
             error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}`  : errorData.detail) || errorData.message || ""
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
export const fetchScopeApi = async (id: number, token: string): Promise<ResponseScopes> => {
    try {
        const responce = await fetch(ENDPOINTS.SCOPES.ALL + `/${id}`, {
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
             error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}`  : errorData.detail) || errorData.message || ""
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
export const editScopeApi = async (data: ScopeType, token: string): Promise<ResponseScope> => {
    try {
        const responce = await fetch(ENDPOINTS.SCOPES.ALL, {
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
             error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}`  : errorData.detail) || errorData.message || ""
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

export const addScopesApi = async (data: RequestScope, token: string): Promise<ResponseScope> => {
    try {
        const responce = await fetch(ENDPOINTS.SCOPES.ALL, {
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
             error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}`  : errorData.detail) || errorData.message || ""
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

export const deleteScopesApi = async (id: number, token: string): Promise<ResponseDeleteScope> => {
    try {
        const responce = await fetch(ENDPOINTS.SCOPES.ALL + `/${id}`, {
            method: "DELETE",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
        })
        if (!responce.ok) {
            const errorData = await responce.json().catch(() => ({}))
            const error = new Error() as any
            error.status = errorData.status || 500
             error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}`  : errorData.detail) || errorData.message || ""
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