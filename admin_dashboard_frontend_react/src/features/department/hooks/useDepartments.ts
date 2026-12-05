import { useMutation, useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query"
import { useSelector } from "react-redux"
import { addDepartmentApi, deleteDepartmentApi, editDepartmentApi, fetchDepartmentApi, fetchDepartmentsApi } from "@/features/department/api/departmentsApi"
import { access_token } from "@/state/states/authSlice"
import type { ResponseDepartments, Department, ResponseDepartment, RequestDepartment } from "@/features/department"

export const useDepartments = (): UseQueryResult<ResponseDepartments> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["departments", "list", token],
        queryFn: () => fetchDepartmentsApi(token as string),
        enabled: token ? true : false,
    })
}

export const useDepartment = (id: number): UseQueryResult<ResponseDepartment> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["departments", "detail", id, token],
        queryFn: () => fetchDepartmentApi(id, token as string),
        enabled: Boolean(token && id),
    })
}

export const useEditDepartment = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (data: Department) => editDepartmentApi(data, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["departments"]
            })
        },
    })
}

export const useAddDepartment = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (data: RequestDepartment) => addDepartmentApi(data, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["departments"]
            })
        },
    })
}

export const useDeleteDepartment = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: number) => deleteDepartmentApi(id, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["departments"]
            })
        },
    })
}