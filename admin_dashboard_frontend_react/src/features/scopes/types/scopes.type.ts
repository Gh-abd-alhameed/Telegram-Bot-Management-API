export interface ScopeType {
    id: number
    name: string
    code: string
    is_protected: boolean
}

export interface RequestScope {
    name: string
    code: string
    is_protected: boolean
}
export interface ResponseScope {
    status: number
    message: string
    data: ScopeType
}
export interface ResponseDeleteScope {
    status: number
    message: string
    data: number
}

export interface ResponseScopes {
    status: number
    message: string
    data: ScopeType[]
}
