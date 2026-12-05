
import { ENDPOINTS } from "@/services/endpoints"
import type { ResponsePaginationApiKeyRoles } from "@/features/api_key_role"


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
