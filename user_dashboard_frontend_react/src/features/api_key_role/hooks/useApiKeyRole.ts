import { useQuery, type UseQueryResult } from "@tanstack/react-query";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import type { ResponsePaginationApiKeyRoles } from "@/features/api_key_role"
import { fetchApiKeyRolesApi } from "@/features/api_key_role/api/apiKeyRoleApi";

export const useApiKeyRoles = (page: number, limit: number): UseQueryResult<ResponsePaginationApiKeyRoles> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["api_key_roles", "list", page, limit, token],
        queryFn: () => fetchApiKeyRolesApi(page, limit, token as string),
        enabled: token ? true : false,
    })
}
