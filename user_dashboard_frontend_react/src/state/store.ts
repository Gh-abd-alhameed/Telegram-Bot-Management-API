import { combineReducers, configureStore } from '@reduxjs/toolkit'
import appSlice from '@/state/states/appSlice'

import {
    persistReducer,
    persistStore,
    FLUSH,
    REHYDRATE,
    PAUSE,
    PERSIST,
    PURGE,
    REGISTER,
} from 'redux-persist';
import { encryptTransform } from 'redux-persist-transform-encrypt';
import authSlice from '@/state/states/authSlice';

const encryptor = encryptTransform({
    secretKey: import.meta.env.VITE_PERSIST_SECRET_KEY || 'my-super-secret-key-32chars',
    onError: function (error) {
        console.error('Encryption/Decryption error:', error);
    },
});

const storage = {
    getItem: (key: string) => {
        return Promise.resolve(localStorage.getItem(key));
    },
    setItem: (key: string, value: string) => {
        return Promise.resolve(localStorage.setItem(key, value));
    },
    removeItem: (key: string) => {
        return Promise.resolve(localStorage.removeItem(key));
    },
};
const persistConfig = {
    key: 'rootappUser',
    storage,
    whitelist: ['app', 'auth'], // يحفظ فقط سلايس app في التخزين
    transforms: [encryptor],
};

const rootReducer = combineReducers({
    app: appSlice,
    auth: authSlice
});


const persistedReducer = persistReducer(persistConfig, rootReducer as any);

export const store = configureStore({
    reducer: persistedReducer,
    middleware: (getDefaultMiddleware) =>
        getDefaultMiddleware({
            serializableCheck: {
                ignoredActions: [FLUSH, REHYDRATE, PAUSE, PERSIST, PURGE, REGISTER],
            },
        }),
});

export const persistor = persistStore(store);

export type RootState = ReturnType<typeof rootReducer>
export type AppDispatch = typeof store.dispatch;