export interface Department {
    id: number
    name: string
    code: string
    note: string
    is_protected: boolean
}

export interface RequestDepartment {
    name: string
    code: string
    note: string
    is_protected: boolean
}


export interface ResponseDepartment {
    status: number
    message: string
    data: Department
}

export interface ResponseDepartments {
    status: number
    message: string
    data: Department[]
}

