import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment, useEffect } from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"
import { useAdmin, useEditAdmin } from "@/features/admins/hooks/useAdmins"
import { Controller, useForm } from "react-hook-form"
import type { EditAdmin } from "@/features/admins"
import { useDepartments } from "@/features/department/hooks/useDepartments"
import { useScopes } from "@/features/scopes"



interface EditDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}


export const EditDialog = ({ open = false, handleClose = () => { }, rowId }: EditDialogProps) => {
    const dispatch = useDispatch()
    const { data, isError } = useAdmin(rowId)
    const { mutate, isPending } = useEditAdmin()
    const { data: dataScopes, isFetching: isFetchingScopes } = useScopes()
    const { data: dataDepartments, isFetching: isFetchingDepartments } = useDepartments()
    const { reset, control, handleSubmit, formState: { errors } } = useForm<EditAdmin>({
        defaultValues: {
            id: 0,
            name: "", // تأكد أنها نص فارغ وليس undefined
            email: "",
            scope_id: null,
            department_id: null,
            is_headquarter: false,
            is_active: true,
            is_protected: false,
        },
    })

    useEffect(() => {
        // تفقد بنية الرد لديك (سواء كانت dataApi.data أو dataApi مباشرة)
        const admin = data?.data;
        if (admin) {
            reset({
                id: admin.id,
                name: admin.name,
                email: admin.email,
                scope_id: admin.scope_id,
                department_id: admin.department_id,
                is_headquarter: Boolean(admin.is_headquarter),
                is_active: Boolean(admin.is_active),
                is_protected: Boolean(admin.is_protected),
            })
        }
    }, [data, reset]);
    useEffect(() => {
        if (isError) {
            dispatch(
                setSnackbar({
                    open: true,
                    msg: "There is an unexpected problem.",
                    status: "error",
                })
            );
            handleClose(false);
        }
    }, [isError, dispatch]);
    const onSubmit = (data: EditAdmin) => {

        // إطلاق الطلب وتمرير المدخلات
        mutate(data, {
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
            component={"form"} onSubmit={handleSubmit(onSubmit)}
        >
            <DialogTitle>Edit</DialogTitle>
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
                        <FormControl error={!!errors.scope_id} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-scope_id">scope</InputLabel>
                            <Controller
                                name="scope_id"
                                control={control}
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
                >Save</Button>
            </DialogActions>
        </Dialog>
    )
}