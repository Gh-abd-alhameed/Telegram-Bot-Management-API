export interface Category {
    id: number
    name: string
    is_protected: boolean
}

export interface PaginationCategories {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: Category[]
}

export interface ResponsePaginationCategories {
    status: number
    message: string
    data: PaginationCategories
}
