import type { AddUser, AssignUserRole, EditUser, ResponsePaginationUsers, ResponseUser } from "@/features/users";
import { ENDPOINTS } from "@/services/endpoints";


export const fetchUsersApi = async (page: number = 1, limit: number = 10, token: string): Promise<ResponsePaginationUsers> => {
    try {
        const response = await fetch(ENDPOINTS.USER.ALL + `?page=${page}&limit=${limit}`, {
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

export const fetchUserApi = async (id: number, token: string): Promise<ResponseUser> => {
    try {
        const response = await fetch(ENDPOINTS.USER.ALL + `/${id}`, {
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

export const addUserApi = async (data: AddUser, token: string): Promise<ResponseUser> => {
    try {
        const response = await fetch(ENDPOINTS.USER.ALL, {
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

export const editUserApi = async (data: EditUser, token: string): Promise<ResponseUser> => {
    try {
        const response = await fetch(ENDPOINTS.USER.ALL, {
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

export const deleteUserApi = async (id: number, token: string): Promise<ResponseUser> => {
    try {
        const response = await fetch(ENDPOINTS.USER.ALL + `/${id}`, {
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

export const assignUserRoleApi = async (data: AssignUserRole, token: string): Promise<AssignUserRole> => {
    try {
        const response = await fetch(ENDPOINTS.USER_ROLE.ASSIGN, {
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

export const deleteUserRoleApi = async (role_id: number, user_id: number, token: string): Promise<AssignUserRole> => {
    try {
        const response = await fetch(ENDPOINTS.USER_ROLE.ALL + `/role/${role_id}/user/${user_id}`, {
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