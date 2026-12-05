
import type { RequestAssignPermissionRole, ResponseDeletePermissionToRole, ResponsePaginationPermissions } from '@/app/types/permissions.type';
import { assignPermissionsRoleApi, deletePermissionsToRoleApi, fetchPermissionsApi } from '@/services/apiClient';
import { access_token } from '@/state/states/authSlice';
import { useMutation, useQuery, useQueryClient, type UseQueryResult } from '@tanstack/react-query';
import { useSelector } from 'react-redux';

export const usePermissions = (): UseQueryResult<ResponsePaginationPermissions> => {
    const token = useSelector(access_token);
    return useQuery({
        queryKey: ["permissions"],
        queryFn: () => fetchPermissionsApi(token as string),
        enabled: token ? true : false,
        staleTime: 1000 * 60 * 60,
        gcTime: 1000 * 60 * 60
    })
}

export const useAssignPermissionRole = () => {
    const token = useSelector(access_token);
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: RequestAssignPermissionRole) => assignPermissionsRoleApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["roles", "permissions"]
            })
        }
    })
}

export const useDeletePermissionRole = () => {
    const token = useSelector(access_token);
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: ({ role_id, permission_id }: RequestAssignPermissionRole) => deletePermissionsToRoleApi(role_id as number, permission_id as number, token as string),
        onSuccess: (data: ResponseDeletePermissionToRole) => {
            queryClient.invalidateQueries({
                queryKey: ["roles", "permissions", data.data.role_id]
            })
        }
    })
}  