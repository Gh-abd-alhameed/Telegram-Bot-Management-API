import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid,  InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment } from "react"
import { useForm, Controller } from "react-hook-form"
import type { RequestAddApiKeyRole } from "@/features/api_key_role";
import { useAddApiKeyRole } from "@/features/api_key_role/hooks/useApiKeyRole";
interface CreateDialogProps {
    open: boolean
    handleClose: any
}

export const CreateDialog = ({ open = false, handleClose = () => { } }: CreateDialogProps) => {
    const { mutate, isPending } = useAddApiKeyRole()
    const { handleSubmit, control, formState: { errors } } = useForm<RequestAddApiKeyRole>({
        defaultValues: {
            role_name: "",
            is_protected: false,
            role_key: ""
        },
    })
    const onSubmit = (data: RequestAddApiKeyRole) => {
        mutate({
            role_name: data.role_name,
            role_key: data.role_key,
            is_protected: Boolean(data.is_protected)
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
                            <InputLabel >Key</InputLabel>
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
                                            disabled={isPending}
                                            error={!!errors.role_key}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="Key"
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
                >create</Button>
            </DialogActions>
        </Dialog >
    )
}
