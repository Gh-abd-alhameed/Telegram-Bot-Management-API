import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment, useEffect } from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"
import { Controller, useForm } from "react-hook-form"
import type { RequestEditApiKeyRole } from "@/features/api_key_role"
import { useApiKeyRole, useEditApiKeyRole } from "@/features/api_key_role/hooks/useApiKeyRole"



interface EditDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}


export const EditDialog = ({ open = false, handleClose = () => { }, rowId }: EditDialogProps) => {
    const dispatch = useDispatch()
    const { data, isError } = useApiKeyRole(rowId)
    const { mutate, isPending } = useEditApiKeyRole()
    const { reset, control, handleSubmit, formState: { errors } } = useForm<RequestEditApiKeyRole>({
        defaultValues: {
            id: 0,
            role_name: "",
            role_key: "",
            is_protected: false
        },
    })
    useEffect(() => {
        // تفقد بنية الرد لديك (سواء كانت dataApi.data أو dataApi مباشرة)
        const apiKeyRole = data?.data;
        if (apiKeyRole) {
            reset({
                id: apiKeyRole.id,
                role_name: apiKeyRole.role_name,
                role_key: apiKeyRole.role_key,
                is_protected: apiKeyRole.is_protected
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
    const onSubmit = (data: RequestEditApiKeyRole) => {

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
                        <FormControl error={!!errors.role_name} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel>name</InputLabel>
                            <Controller
                                name="role_name"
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
                                            error={!!errors.role_name}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="name"
                                        />
                                        {
                                            !!errors.role_name && (
                                                <FormHelperText>
                                                    {errors.role_name.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.role_key} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >key</InputLabel>
                            <Controller
                                name="role_key"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$/,
                                        message: "The field value is incorrect."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.role_key}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="key"
                                        />
                                        {
                                            !!errors.role_key && (
                                                <FormHelperText>
                                                    {errors.role_key.message}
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