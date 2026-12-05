import { Box, Button, FormControl, FormHelperText, Grid, InputLabel, OutlinedInput, } from '@mui/material';
import Container from '@mui/material/Container';
import LogoSite from "@/assets/images/logo.svg"
import { useState } from 'react';
import { useLogin } from '@/features/auth/hooks/useLogin';
import { useSelector } from 'react-redux';
import { isAuth } from '@/state/states/authSlice';
import { Navigate } from 'react-router';
import { ROUTES } from '@/routes/paths';



export const LoginPage = () => {
    const { mutate, isPending } = useLogin()
    const is_auth = useSelector(isAuth)

    const [data, setData] = useState({
        username: {
            field: {
                value: "",
                pattern: /^(?!.*\.\.)(?!.*_)(?!^\.)(?!.*\.$)[a-z0-9._]+$/
            },
            error: {
                status: false,
                msg: ""
            }
        },
        password: {
            field: {
                value: "",
                pattern: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$/,
                show: false
            },
            error: {
                status: false,
                msg: ""
            }
        }
    })

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (data.username.error.status || data.password.error.status || data.username.field.value.length <= 0 || data.password.field.value.length <= 0) {
            return
        }
        // إطلاق الطلب وتمرير المدخلات
        mutate({ username: (data.username.field.value as string), password: data.password.field.value });
    };
    if (is_auth) {
        return <Navigate to={ROUTES.ROOT} replace={true} />
    }


    return (
        <Container maxWidth={false}>

            <Box
                component="form" onSubmit={handleSubmit}
                sx={{
                    width: "100%",
                    height: "100vh",
                    display: 'flex',
                    justifyContent: "center",
                    alignItems: "center"
                }}

            >

                <Grid container
                    size={{
                        xs: 12,
                        lg: 8
                    }} spacing={2} sx={{ justifyContent: "center", }}>
                    <Grid size={12}>
                        <Box
                            sx={{
                                pb: 2,
                                display: "flex",
                                justifyContent: "center"
                            }}
                        >
                            <img src={LogoSite} width={120} />
                        </Box>
                    </Grid>

                    <Grid

                        size={{
                            xs: 12,
                            lg: 8
                        }}>
                        <FormControl error={data.username.error.status} fullWidth sx={{ minWidth: 120, mb: data.username.error.status ? 2 : 0 }} size="small">
                            <InputLabel id="demo-select-small-username">username</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-username"
                                error={data.username.error.status}
                                value={data.username.field.value}
                                disabled={false}
                                fullWidth
                                size="small"
                                label="username"
                                required
                                onChange={(e) => {
                                    e.defaultPrevented
                                    const pattern = new RegExp(data.username.field.pattern)
                                    if (pattern.test(e.target.value) || e.target.value.length <= 0) {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                username: {
                                                    field: {
                                                        ...pre.username.field,
                                                        value: e.target.value
                                                    },
                                                    error: {
                                                        status: false,
                                                        msg: ""
                                                    }
                                                }
                                            }
                                        })
                                    } else {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                username: {
                                                    field: {
                                                        ...pre.username.field,
                                                        value: e.target.value
                                                    },
                                                    error: {
                                                        status: true,
                                                        msg: "The value is incorrect."
                                                    }
                                                }
                                            }
                                        })
                                    }
                                }}
                            />
                            {
                                data.username.error.status && (
                                    <FormHelperText error id="username-error" sx={{
                                        position: "absolute",
                                        top: "100%",
                                        left: 0,
                                        whiteSpace: "normal"
                                    }}>
                                        {data.username.error.msg}
                                    </FormHelperText>
                                )
                            }
                        </FormControl>
                    </Grid>
                    <Grid size={{
                        xs: 12,
                        lg: 8
                    }}>
                        <FormControl error={data.password.error.status} fullWidth sx={{ minWidth: 120, mb: data.password.error.status ? 2 : 0 }} size="small">
                            <InputLabel id="demo-select-small-password">password</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-password"
                                error={data.password.error.status}
                                value={data.password.field.value}
                                disabled={false}
                                fullWidth
                                size="small"
                                required
                                type='password'
                                label="password"
                                onChange={(e) => {
                                    e.defaultPrevented
                                    const pattern = new RegExp(data.password.field.pattern)
                                    if (pattern.test(e.target.value) || e.target.value.length <= 0) {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                password: {
                                                    field: {
                                                        ...pre.password.field,
                                                        value: e.target.value
                                                    },
                                                    error: {
                                                        status: false,
                                                        msg: ""
                                                    }
                                                }
                                            }
                                        })
                                    } else {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                password: {
                                                    field: {
                                                        ...pre.password.field,
                                                        value: e.target.value
                                                    },
                                                    error: {
                                                        status: true,
                                                        msg: "Min 8 chars: uppercase, lowercase, number, and special character"
                                                    }
                                                }
                                            }
                                        })
                                    }
                                }}

                            />
                            <FormHelperText error id="password-error" sx={{
                                position: "absolute",
                                top: "100%",
                                left: 0,
                                whiteSpace: "normal"
                            }}>
                                {
                                    data.password.error.status &&
                                    data.password.error.msg
                                }
                            </FormHelperText>
                        </FormControl>
                    </Grid>
                    <Grid
                        size={{
                            xs: 12,
                            lg: 5
                        }}>
                        <Button
                            disabled={
                                data.username.field.value.length <= 0 || data.password.field.value.length <= 0 || data.username.error.status || data.password.error.status
                            }
                            type='submit'
                            onClick={handleSubmit}
                            loading={isPending}
                            variant='contained' fullWidth>
                            Login
                        </Button>
                    </Grid>
                </Grid>
            </Box>
        </Container >
    )
}

