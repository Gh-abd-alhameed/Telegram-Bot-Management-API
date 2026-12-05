import {  useMutation, useQuery, useQueryClient,  type UseQueryResult } from "@tanstack/react-query";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import type { AssignApiKeyPermission, RequestAddApiKeyRole, RequestEditApiKeyRole,  ResponseApiKeyRoleWithPermissions, ResponsePaginationApiKeyRoles } from "@/features/api_key_role"
import { addApiKeyRoleApi, assignApiKeyRolePermissionApi, deleteApiKeyRoleApi, deleteApiKeyRolePermissionApi, editApiKeyRoleApi, fetchApiKeyRoleApi, fetchApiKeyRolesApi } from "@/features/api_key_role/api/apiKeyRoleApi";

export const useApiKeyRoles = (page: number, limit: number): UseQueryResult<ResponsePaginationApiKeyRoles> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["api_key_roles", "list", page, limit, token],
        queryFn: () => fetchApiKeyRolesApi(page, limit, token as string),
        enabled: token ? true : false,
    })
}

export const useApiKeyRole = (id: number): UseQueryResult<ResponseApiKeyRoleWithPermissions> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["api_key_roles", "detail", id, token],
        queryFn: () => fetchApiKeyRoleApi(id, token as string),
        enabled: Boolean(token && id),
    })
}

export const useAddApiKeyRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (data: RequestAddApiKeyRole) => addApiKeyRoleApi(data, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["api_key_roles"]
            })
        },
    })
}

export const useEditApiKeyRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (data: RequestEditApiKeyRole) => editApiKeyRoleApi(data, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["api_key_roles"]
            })
        },
    })
}

export const useDeleteApiKeyRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: number) => deleteApiKeyRoleApi(id, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["api_key_roles"]
            })
        },
    })
}

export const useAssignApiKeyRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (data: AssignApiKeyPermission) => assignApiKeyRolePermissionApi(data, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["api_key_roles"]
            })
        },
    })
}

export const useDeleteApiKeyRolePermission = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ perm_id, role_id }: { perm_id: number, role_id: number }) => deleteApiKeyRolePermissionApi(perm_id, role_id, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["api_key_roles"]
            })
        },
    })
}


