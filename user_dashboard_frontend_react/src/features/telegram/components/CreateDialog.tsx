
import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment } from "react"
import { useForm, Controller } from "react-hook-form"
import type { AddTelegramBot } from "@/features/telegram";
import { useAddTelegramBot } from "@/features/telegram/hooks/useTelegram";
interface CreateDialogProps {
    open: boolean
    handleClose: any
}


export const CreateDialog = ({ open = false, handleClose = () => { } }: CreateDialogProps) => {
    const { mutate, isPending } = useAddTelegramBot()
    const { handleSubmit, control, formState: { errors } } = useForm<AddTelegramBot>({
        defaultValues: {
            name: "",
            is_active: true,
            department_id: null,
            bot_token: "",
            api_key_id: null
        },
    })
    const onSubmit = (data: AddTelegramBot) => {
        mutate({
            name: data.name,
            is_active: Boolean(data.is_active),
            department_id: data.department_id,
            bot_token: data.bot_token,
            api_key_id: data.api_key_id,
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
                        <FormControl error={!!errors.bot_token} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-bot_token">bot token</InputLabel>
                            <Controller
                                name="bot_token"
                                control={control}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            disabled={isPending}
                                            error={!!errors.bot_token}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="bot_token"
                                        />
                                        {
                                            !!errors.bot_token && (
                                                <FormHelperText>
                                                    {errors.bot_token.message}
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