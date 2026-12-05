import {  useMutation, useQuery, useQueryClient,  type UseQueryResult } from "@tanstack/react-query";

import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import type {  ResponsePaginationRoles,  ResponseRole, RequestRole,  ResponseRoleWithPermissions } from "@/features/roles"
import { addRoleApi, deleteRoleApi, fetchRoleApi, fetchRolePermissionsApi, fetchRolesApi } from "@/features/roles/api/rolesApi";

export const useRoles = (page: number, limit: number, applies_to: "both" | "user" | "admin" = "both"): UseQueryResult<ResponsePaginationRoles> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["roles", "list", page, limit,applies_to, token],
        queryFn: () => fetchRolesApi(page, limit, applies_to, token as string),
        enabled: token ? true : false,
    })
}

export const useRole = (id: number): UseQueryResult<ResponseRole> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["roles", "detail", id, token],
        queryFn: () => fetchRoleApi(id, token as string),
        enabled: Boolean(token && id),
    })
}

export const useRoleWithPermissions = (id: number): UseQueryResult<ResponseRoleWithPermissions> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["roles", "permissions", id, token],
        queryFn: () => fetchRolePermissionsApi(id, token as string),
        enabled: Boolean(token && id),
    })
}



export const useAddRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (data: RequestRole) => addRoleApi(data, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["roles"]
            })
        },
    })
}

export const useDeleteRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: number) => deleteRoleApi(id, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["roles"]
            })
        },
    })
}