import { keepPreviousData, useQuery, type UseQueryResult } from "@tanstack/react-query";
import type { ResponsePaginationCategories } from "@/features/categories";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { fetchCategoriesApi } from "@/features/categories/api/categoriesApi";

export const useCategories = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationCategories, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["categories", "list", page, limit, token],
        queryFn: () => fetchCategoriesApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}