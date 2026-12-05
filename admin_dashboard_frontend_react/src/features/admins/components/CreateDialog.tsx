
import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, IconButton, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment, useState } from "react"
import { useAddAdmin } from "@/features/admins/hooks/useAdmins"

import { useScopes } from "@/features/scopes";
import { useDepartments } from "@/features/department/hooks/useDepartments";
import VisibilityIcon from '@mui/icons-material/Visibility';
import VisibilityOffIcon from '@mui/icons-material/VisibilityOff';

import { useForm, Controller } from "react-hook-form"
import type { AddAdmin } from "../types/admins.type";
interface CreateDialogProps {
    open: boolean
    handleClose: any
}


export const CreateDialog = ({ open = false, handleClose = () => { } }: CreateDialogProps) => {
    const { mutate, isPending } = useAddAdmin()
    const { data: dataScopes, isFetching: isFetchingScopes } = useScopes()
    const { data: dataDepartments, isFetching: isFetchingDepartments } = useDepartments()
    const [showPassword, setShowPassord] = useState(false)
    const {  handleSubmit, control, formState: { errors } } = useForm<AddAdmin>({
        defaultValues: {
            name: "", // تأكد أنها نص فارغ وليس undefined
            username: "",
            email: "",
            password: "",
            scope_id: null,
            department_id: null,
            is_headquarter: false,
            is_active: true,
            is_protected: false,
        },
    })


    const onSubmit = (data: AddAdmin) => {
        mutate({
            name: data.name,
            email: data.email,
            username: data.username,
            password: data.password,
            scope_id: data.scope_id,
            department_id: data.department_id,
            is_active: Boolean(data.is_active),
            is_headquarter: Boolean(data.is_headquarter),
            is_protected: Boolean(data.is_protected),
        }, {
            onSuccess: () => {
                handleClose(false)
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
            component="form" onSubmit={handleSubmit(onSubmit)}
        >
            <DialogTitle>Create</DialogTitle>
            <DialogContent>
                <Grid container size={12} sx={{
                    pt: 1
                }}>
                    <Grid size={12}>
                        <FormControl error={!!errors.name} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-name">name</InputLabel>
                            <Controller
                                name="name"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    minLength: {
                                        value: 2,
                                        message: "The minimum number of characters is 2.",
                                    },
                                    maxLength: {
                                        value: 150,
                                        message: "The maximum number of characters is 150",
                                    },
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.name}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="name"
                                        />
                                        {
                                            !!errors.name && (
                                                <FormHelperText>
                                                    {errors.name.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.username} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-username">username</InputLabel>
                            <Controller
                                name="username"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^(?!.*\.\.)(?!.*_)(?!^\.)(?!.*\.$)[a-z0-9._]+$/,
                                        message: "The field value is incorrect."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            disabled={isPending}
                                            error={!!errors.username}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="username"
                                        />
                                        {
                                            !!errors.username && (
                                                <FormHelperText>
                                                    {errors.username.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.email} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-email">email</InputLabel>
                            <Controller
                                name="email"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^(?!\.)[a-zA-Z0-9._%+-]+(?<!\.)@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/,
                                        message: "The field value is incorrect."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.email}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="email"
                                        />
                                        {
                                            !!errors.email && (
                                                <FormHelperText>
                                                    {errors.email.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.password} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >password</InputLabel>
                            <Controller
                                name="password"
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
                                            error={!!errors.password}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="password"
                                            type={showPassword ? "text" : "password"}
                                            endAdornment={
                                                showPassword ? (
                                                    <IconButton
                                                        color={!!errors.password ? "error" : "default"}
                                                        onClick={() => {
                                                            setShowPassord(false)
                                                        }}
                                                        tabIndex={-1}
                                                    >
                                                        <VisibilityOffIcon fontSize="small" />
                                                    </IconButton>
                                                ) : (
                                                    <IconButton
                                                        color={!!errors.password ? "error" : "default"}
                                                        onClick={() => {
                                                            setShowPassord(true)
                                                        }}
                                                        tabIndex={-1}
                                                    >
                                                        <VisibilityIcon fontSize="small" />
                                                    </IconButton>
                                                )
                                            }
                                        />
                                        {
                                            !!errors.password && (
                                                <FormHelperText>
                                                    {errors.password.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.scope_id} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-scope_id">scope</InputLabel>
                            <Controller
                                name="scope_id"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            error={!!errors.scope_id}
                                            label="scope"
                                            value={field.value || ""}
                                        >
                                            {
                                                isFetchingScopes && (
                                                    <MenuItem>
                                                        Loading......
                                                    </MenuItem>
                                                )
                                            }
                                            {
                                                dataScopes?.data && dataScopes.data.map(el => {
                                                    return (
                                                        <MenuItem key={el.id} value={el.id}>
                                                            {el.name}
                                                        </MenuItem>
                                                    )
                                                })
                                            }
                                        </Select>
                                        {
                                            !!errors.scope_id && (
                                                <FormHelperText >
                                                    {errors.scope_id.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.department_id} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-department_id">department</InputLabel>
                            <Controller
                                name="department_id"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            error={!!errors.department_id}
                                            label="department"
                                            value={field.value || ""}
                                        >
                                            {
                                                isFetchingDepartments && (
                                                    <MenuItem >
                                                        Loading......
                                                    </MenuItem>
                                                )
                                            }
                                            {
                                                dataDepartments?.data && dataDepartments.data.map(el => {
                                                    return (
                                                        <MenuItem key={el.id} value={el.id}>
                                                            {el.name}
                                                        </MenuItem>
                                                    )
                                                })
                                            }
                                        </Select>
                                        {
                                            !!errors.department_id && (
                                                <FormHelperText >
                                                    {errors.department_id.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-is_headquarter">headquarter</InputLabel>
                            <Controller
                                name="is_headquarter"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="headquarter"
                                        >
                                            <MenuItem value={"true"}>
                                                true
                                            </MenuItem>
                                            <MenuItem value={"false"}>
                                                false
                                            </MenuItem>
                                        </Select>
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-is_active">active</InputLabel>
                            <Controller
                                name="is_active"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="active"
                                        >
                                            <MenuItem value={"true"}>
                                                true
                                            </MenuItem>
                                            <MenuItem value={"false"}>
                                                false
                                            </MenuItem>
                                        </Select>
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-protected">protected</InputLabel>
                            <Controller
                                name="is_protected"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="protected"
                                        >
                                            <MenuItem value={"true"}>
                                                true
                                            </MenuItem>
                                            <MenuItem value={"false"}>
                                                false
                                            </MenuItem>
                                        </Select>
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
                >create</Button>
            </DialogActions>
        </Dialog >
    )
}