import { createSlice } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'

import type { RootState } from '@/state/store'


export interface AppState {
    access_token: String | null,
    isAuth: boolean,
    data: any
}

const initialState: AppState = {
    access_token: null,
    isAuth: false,
    data: null
}


export const authSlice = createSlice({
    name: "auth",
    initialState,
    reducers: {
        login: (state, action: PayloadAction<AppState>) => {
            state.access_token = action.payload.access_token
            state.isAuth = true
            state.data = action.payload.data
        },
        logout: state => {
            state.access_token = null
            state.isAuth = false
            state.data = null
        }
    }
})


export const { login, logout } = authSlice.actions;

export const access_token = (state: RootState) => state.auth.access_token
export const isAuth = (state: RootState) => state.auth.isAuth
export const userData = (state: RootState) => state.auth.data

export default authSlice.reducer