
import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment } from "react"
import { useAddAiServer } from "@/features/AiServer/hooks/useAiServer"



import { useForm, Controller } from "react-hook-form"
import type { AddAiServer } from "@/features/AiServer";
interface CreateDialogProps {
    open: boolean
    handleClose: any
}


export const CreateDialog = ({ open = false, handleClose = () => { } }: CreateDialogProps) => {
    const { mutate, isPending } = useAddAiServer()
    const { handleSubmit, control, formState: { errors } } = useForm<AddAiServer>({
        defaultValues: {
            name: "", // تأكد أنها نص فارغ وليس undefined
            api_key: "",
            base_url: "",
            priority: 1,
            provider_type: "",
            timeout_seconds: 60,
            is_active: true,
            is_protected: false,
        },
    })
    const onSubmit = (data: AddAiServer) => {
        mutate({
            name: data.name,
            api_key: data.api_key,
            base_url: data.base_url,
            priority: data.priority,
            provider_type: data.provider_type,
            timeout_seconds: data.timeout_seconds,
            is_active: Boolean(data.is_active),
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
                            <InputLabel>name</InputLabel>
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
                        <FormControl error={!!errors.provider_type} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >provider type</InputLabel>
                            <Controller
                                name="provider_type"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            disabled={isPending}
                                            error={!!errors.provider_type}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="provider type"
                                        />
                                        {
                                            !!errors.provider_type && (
                                                <FormHelperText>
                                                    {errors.provider_type.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.base_url} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel>base url</InputLabel>
                            <Controller
                                name="base_url"
                                control={control}
                                rules={{
                                    required: "This field is required.",

                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.base_url}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="base url"
                                        />
                                        {
                                            !!errors.base_url && (
                                                <FormHelperText>
                                                    {errors.base_url.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.api_key} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >api key</InputLabel>
                            <Controller
                                name="api_key"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}

                                            error={!!errors.api_key}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="api key"
                                        />
                                        {
                                            !!errors.api_key && (
                                                <FormHelperText>
                                                    {errors.api_key.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>

                    <Grid size={12}>
                        <FormControl error={!!errors.timeout_seconds} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >timeout seconds</InputLabel>
                            <Controller
                                name="timeout_seconds"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^[0-9]+$/,
                                        message: "The field value is incorrect."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            error={!!errors.timeout_seconds}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="timeout seconds"
                                            type="number"
                                        />
                                        {
                                            !!errors.timeout_seconds && (
                                                <FormHelperText>
                                                    {errors.timeout_seconds.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.priority} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >priority</InputLabel>
                            <Controller
                                name="priority"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^[0-9]+$/,
                                        message: "The field value is incorrect."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            error={!!errors.priority}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="priority"
                                            type="number"
                                        />
                                        {
                                            !!errors.priority && (
                                                <FormHelperText>
                                                    {errors.priority.message}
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
                            <InputLabel>active</InputLabel>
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
                            <InputLabel>protected</InputLabel>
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