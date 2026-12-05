import { keepPreviousData, useMutation, useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import type { AddCategory, EditCategory, ResponseCategory, ResponsePaginationCategories } from "@/features/categories";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { addCategoryApi, deleteCategoryApi, editCategoryApi, fetchCategoriesApi, fetchCategoryApi } from "@/features/categories/api/categoriesApi";

export const useCategories = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationCategories, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["categories", "list", page, limit, token],
        queryFn: () => fetchCategoriesApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}

export const useCategory = (id: number): UseQueryResult<ResponseCategory, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["categories", "detail", id, token],
        queryFn: () => fetchCategoryApi(id, token as string),
        enabled: token ? true : false,
    })
}

export const useAddCategory = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AddCategory) => addCategoryApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["categories"]
            })
        }
    })
}

export const useEditCategory = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: EditCategory) => editCategoryApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["categories"]
            })
        }
    })
}

export const useDeleteCategory = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => deleteCategoryApi(id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["categories"]
            })
        }
    })
}