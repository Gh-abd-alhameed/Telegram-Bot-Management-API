import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, IconButton, InputLabel,  OutlinedInput } from "@mui/material"
import { Fragment, useEffect, useState } from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"

import { Controller, useForm } from "react-hook-form"

import { useAccountPassword, useCheckAuth } from "@/features/auth/hooks/useLogin"
import type { EditAccountPassword } from "@/features/auth"
import { logout } from "@/state/states/authSlice"

import VisibilityIcon from '@mui/icons-material/Visibility';
import VisibilityOffIcon from '@mui/icons-material/VisibilityOff';

interface EditPasswordAdminProps {
    open: boolean
    handleClose: any
}


export const EditPasswordAdmin = ({ open = false, handleClose = () => { } }: EditPasswordAdminProps) => {
    const dispatch = useDispatch()
    const { mutate, isPending } = useAccountPassword()
    const { data } = useCheckAuth()
    const [showOldPassword, setShowOldPassword] = useState(false)
    const [showNewPassword, setShowNewPassword] = useState(false)
    const [showConfirmPassword, setShowConfirmPassword] = useState(false)
    const { reset, control, watch, handleSubmit, formState: { errors } } = useForm<EditAccountPassword>({
        defaultValues: {
            id: 0,
            old_password: "",
            new_password: "",
            confirm_password: "",
        },
    })
    console.log(data)
    const newPassword = watch("new_password");
    useEffect(() => {
        reset({
            id: data?.data.admin.id,
            old_password: "",
            new_password: "",
            confirm_password: "",
        })
    }, [reset, data])
    const onSubmit = (data: EditAccountPassword) => {
        mutate({
            id: data.id,
            new_password: data.new_password,
            old_password: data.old_password,
            confirm_password: data.confirm_password
        }, {
            onSuccess: (data) => {
                handleClose(false)
                dispatch(setSnackbar({
                    status: "success",
                    open: true,
                    msg: data.message
                }))
                dispatch(logout())
            }
        })
    };
    return (
        <Dialog
            fullWidth={true}
            open={open}
            onClose={() => {
                handleClose(false)
            }}
            component={"form"} onSubmit={handleSubmit(onSubmit)}
        >
            <DialogTitle>Edit</DialogTitle>
            <DialogContent>
                <Grid container size={12} sx={{
                    pt: 1
                }}>
                    <Grid size={12}>
                        <FormControl error={!!errors.old_password} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >old password</InputLabel>
                            <Controller
                                name="old_password"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$/,
                                        message: "It must contain an uppercase letter, lowercase letters, numbers, and a special character."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="new-password"
                                            error={!!errors.old_password}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="old password "
                                            type={showOldPassword ? "text" : "password"}
                                            endAdornment={
                                                showOldPassword ? (
                                                    <IconButton
                                                        color={!!errors.old_password ? "error" : "default"}
                                                        onClick={() => {
                                                            setShowOldPassword(false)
                                                        }}
                                                        tabIndex={-1}
                                                    >
                                                        <VisibilityOffIcon fontSize="small" />
                                                    </IconButton>
                                                ) : (
                                                    <IconButton
                                                        color={!!errors.old_password ? "error" : "default"}
                                                        onClick={() => {
                                                            setShowOldPassword(true)
                                                        }}
                                                        tabIndex={-1}
                                                    >
                                                        <VisibilityIcon fontSize="small" />
                                                    </IconButton>
                                                )
                                            }
                                        />
                                        {
                                            !!errors.old_password && (
                                                <FormHelperText>
                                                    {errors.old_password.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.new_password} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >new password</InputLabel>
                            <Controller
                                name="new_password"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$/,
                                        message: "It must contain an uppercase letter, lowercase letters, numbers, and a special character."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="new-password"
                                            error={!!errors.new_password}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="new password "
                                            type={showNewPassword ? "text" : "password"}
                                            endAdornment={
                                                showNewPassword ? (
                                                    <IconButton
                                                        color={!!errors.new_password ? "error" : "default"}
                                                        onClick={() => {
                                                            setShowNewPassword(false)
                                                        }}
                                                        tabIndex={-1}
                                                    >
                                                        <VisibilityOffIcon fontSize="small" />
                                                    </IconButton>
                                                ) : (
                                                    <IconButton
                                                        color={!!errors.new_password ? "error" : "default"}
                                                        onClick={() => {
                                                            setShowNewPassword(true)
                                                        }}
                                                        tabIndex={-1}
                                                    >
                                                        <VisibilityIcon fontSize="small" />
                                                    </IconButton>
                                                )
                                            }
                                        />
                                        {
                                            !!errors.new_password && (
                                                <FormHelperText>
                                                    {errors.new_password.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.confirm_password} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >confirm password</InputLabel>
                            <Controller
                                name="confirm_password"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$/,
                                        message: "It must contain an uppercase letter, lowercase letters, numbers, and a special character."
                                    },
                                    validate: (value) => {
                                        return value === newPassword || "The passwords do not match."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="new-password"
                                            error={!!errors.confirm_password}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="confirm password"
                                            type={showConfirmPassword ? "text" : "password"}
                                            endAdornment={
                                                showConfirmPassword ? (
                                                    <IconButton
                                                        color={!!errors.confirm_password ? "error" : "default"}
                                                        onClick={() => {
                                                            setShowConfirmPassword(false)
                                                        }}
                                                        tabIndex={-1}
                                                    >
                                                        <VisibilityOffIcon fontSize="small" />
                                                    </IconButton>
                                                ) : (
                                                    <IconButton
                                                        color={!!errors.confirm_password ? "error" : "default"}
                                                        onClick={() => {
                                                            setShowConfirmPassword(true)
                                                        }}
                                                        tabIndex={-1}
                                                    >
                                                        <VisibilityIcon fontSize="small" />
                                                    </IconButton>
                                                )
                                            }
                                        />
                                        {
                                            !!errors.confirm_password && (
                                                <FormHelperText>
                                                    {errors.confirm_password.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                </Grid>
            </DialogContent>
            <DialogActions>
                <Button onClick={() => handleClose(false)}>Cancel</Button>
                <Button
                    type="submit"
                    disabled={isPending}
                    loading={isPending}
                >send</Button>
            </DialogActions>
        </Dialog>
    )
}