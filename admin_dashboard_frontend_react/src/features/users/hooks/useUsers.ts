import { keepPreviousData, useMutation, useQuery, useQueryClient,  type UseQueryResult } from "@tanstack/react-query";
import type { AddUser, AssignUserRole, EditUser, ResponsePaginationUsers, ResponseUser } from "@/features/users";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { addUserApi, assignUserRoleApi, deleteUserApi, deleteUserRoleApi, editUserApi, fetchUserApi, fetchUsersApi } from "@/features/users/api/usersApi";

export const useUsers = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationUsers, Error> => {
    const token = useSelector(access_token)
    // page = (page == 0) ? 1 : page
    return useQuery({
        queryKey: ["users", "list", page, limit, token],
        queryFn: () => fetchUsersApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}

export const useUser = (id: number): UseQueryResult<ResponseUser, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["users", "detail", id, token],
        queryFn: () => fetchUserApi(id, token as string),
        enabled: token ? true : false,
    })
}

export const useAddUser = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AddUser) => addUserApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["users"]
            })
        }
    })
}

export const useEditUser = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: EditUser) => editUserApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["users"]
            })
        }
    })
}

export const useDeleteUser = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => deleteUserApi(id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["users"]
            })
        }
    })
}

export const useAssignUserRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AssignUserRole) => assignUserRoleApi(data, token as string),
        onSuccess: (_data, variables) => {
            queryClient.invalidateQueries({
                queryKey: ["users", "detail", variables.user_id, token]
            })
        }
    })
}

export const useDeleteUserRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AssignUserRole) => deleteUserRoleApi(data.role_id, data.user_id, token as string),
        onSuccess: (_data, variables) => {
            queryClient.invalidateQueries({
                queryKey: ["users", "detail", variables.user_id, token]
            })
        }
    })
}