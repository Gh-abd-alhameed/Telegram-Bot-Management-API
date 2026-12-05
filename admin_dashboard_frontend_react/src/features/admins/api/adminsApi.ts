import type { AddAdmin, AssignAdminRole, EditAdmin, ResponseAdmin, ResponsePaginationAdmins } from "@/features/admins";
import { ENDPOINTS } from "@/services/endpoints";


export const fetchAdminsApi = async (page: number = 1, limit: number = 10, token: string): Promise<ResponsePaginationAdmins> => {
    try {
        const response = await fetch(ENDPOINTS.ADMINS.ALL + `?page=${page}&limit=${limit}`, {
            method: "GET",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            }
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            console.log(errorData)
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const fetchAdminApi = async (id: number, token: string): Promise<ResponseAdmin> => {
    try {
        const response = await fetch(ENDPOINTS.ADMINS.ALL + `/${id}`, {
            method: "GET",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            }
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            console.log(errorData)
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const addAdminsApi = async (data: AddAdmin, token: string): Promise<ResponseAdmin> => {
    try {
        const response = await fetch(ENDPOINTS.ADMINS.ALL, {
            method: "POST",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify(data)
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const editAdminsApi = async (data: EditAdmin, token: string): Promise<ResponseAdmin> => {
    try {
        const response = await fetch(ENDPOINTS.ADMINS.ALL, {
            method: "PATCH",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify(data)
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}


export const deleteAdminApi = async (id: number, token: string): Promise<ResponseAdmin> => {
    try {
        const response = await fetch(ENDPOINTS.ADMINS.ALL + `/${id}`, {
            method: "DELETE",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const assignAdminsRoleApi = async (data: AssignAdminRole, token: string): Promise<AssignAdminRole> => {
    try {
        const response = await fetch(ENDPOINTS.ADMIN_ROLE.ASSIGN, {
            method: "POST",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify(data)
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const deleteAdminRoleApi = async (role_id: number, admin_id: number, token: string): Promise<AssignAdminRole> => {
    try {
        const response = await fetch(ENDPOINTS.ADMIN_ROLE.ALL + `/role/${role_id}/admin/${admin_id}`, {
            method: "DELETE",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}