import { keepPreviousData, useMutation, useQuery, useQueryClient,  type UseQueryResult } from "@tanstack/react-query";
import type { AddAdmin, AssignAdminRole, EditAdmin, ResponseAdmin, ResponsePaginationAdmins } from "@/features/admins";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { addAdminsApi, assignAdminsRoleApi, deleteAdminApi, deleteAdminRoleApi, editAdminsApi, fetchAdminApi, fetchAdminsApi } from "@/features/admins/api/adminsApi";


export const useAdmins = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationAdmins, Error> => {
    const token = useSelector(access_token)
    // page = (page == 0) ? 1 : page
    return useQuery({
        queryKey: ["admins", "list", page, limit, token],
        queryFn: () => fetchAdminsApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}
export const useAdmin = (id: number): UseQueryResult<ResponseAdmin, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["admins", "detail", id, token],
        queryFn: () => fetchAdminApi(id, token as string),
        enabled: token ? true : false,
        
    })
}


export const useAddAdmin = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AddAdmin) => addAdminsApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["admins"]
            })
        }
    })
}


export const useEditAdmin = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: EditAdmin) => editAdminsApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["admins"]
            })
        }
    })
}

export const useDeleteAdmin = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => deleteAdminApi(id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["admins"]
            })
        }
    })
}

export const useAssignAdminRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AssignAdminRole) => assignAdminsRoleApi(data, token as string),
        onSuccess: (_data, variables) => {
            queryClient.invalidateQueries({
                queryKey: ["admins", "detail", variables.admin_id, token]
            })
        }
    })
}

export const useDeleteAdminRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AssignAdminRole) => deleteAdminRoleApi(data.role_id, data.admin_id, token as string),
        onSuccess: (_data, variables) => {
            queryClient.invalidateQueries({
                queryKey: ["admins", "detail", variables.admin_id, token]
            })
        }
    })
}