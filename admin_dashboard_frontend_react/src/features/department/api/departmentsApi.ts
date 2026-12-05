
import { ENDPOINTS } from "@/services/endpoints"
import type { ResponseDepartments, Department, ResponseDepartment, RequestDepartment } from "@/features/department"





export const fetchDepartmentsApi = async (token: string): Promise<ResponseDepartments> => {
    try {
        const responce = await fetch(ENDPOINTS.DEPARTMENTS.ALL, {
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
export const fetchDepartmentApi = async (id: number, token: string): Promise<ResponseDepartment> => {
    try {
        const responce = await fetch(ENDPOINTS.DEPARTMENTS.ALL + `/${id}`, {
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

export const editDepartmentApi = async (data: Department, token: string): Promise<ResponseDepartment> => {
    try {
        const responce = await fetch(ENDPOINTS.DEPARTMENTS.ALL, {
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


export const addDepartmentApi = async (data: RequestDepartment, token: string): Promise<ResponseDepartment> => {
    try {
        const responce = await fetch(ENDPOINTS.DEPARTMENTS.ALL, {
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

export const deleteDepartmentApi = async (id: number, token: string): Promise<ResponseDepartment> => {
    try {
        const responce = await fetch(ENDPOINTS.DEPARTMENTS.ALL + `/${id}`, {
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