

import { Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, LinearProgress, MenuItem, Select } from "@mui/material"
import { Controller, useForm } from "react-hook-form"
import { Fragment } from "react/jsx-runtime"

import { useCategories } from "@/features/categories/hooks/useCategories"
import { useAssignCategoryAiDataset } from "@/features/ai_datasets/hooks/useAiDatasets"

interface Props {
    open: boolean
    handleClose: any
    rowId: number
}
interface InputForm {
    category_id: number | null
}
export const AssignCategoryDatasetDialog = ({ open = false, handleClose = () => { }, rowId }: Props) => {
    const { data, isFetching } = useCategories(1, 1000)
    const { mutate, isPending } = useAssignCategoryAiDataset()
    const { reset, handleSubmit, formState: { errors }, control } = useForm<InputForm>({
        defaultValues: {
            category_id: null
        }
    })
    const onSubmit = (data: InputForm) => {
        mutate({
            dataset_id: rowId,
            category_id: Number(data.category_id)
        }, {
            onSuccess: () => {
                reset({
                    category_id: null
                })
            }
        })
    }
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
            {
                (isPending) && (
                    <Box sx={{
                        pb: 1
                    }}>
                        <LinearProgress aria-label="Loading…" variant="indeterminate" />
                    </Box>
                )
            }
            <DialogContent>
                <Grid container size={12} sx={{
                    pt: 1
                }}>
                    <Grid size={12}>
                        <FormControl error={!!errors.category_id} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >category</InputLabel>
                            <Controller
                                name="category_id"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            error={!!errors.category_id}
                                            label="category"
                                            value={field.value || ""}
                                        >
                                            {
                                                isFetching && (
                                                    <MenuItem>
                                                        Loading......
                                                    </MenuItem>
                                                )
                                            }
                                            {
                                                (data?.data && data.data.total_count > 0) && data?.data?.items.map(el => {
                                                    return (
                                                        <MenuItem key={el.id} value={el.id as number}>
                                                            {el.name}
                                                        </MenuItem>
                                                    )
                                                })
                                            }
                                        </Select>
                                        {
                                            !!errors.category_id && (
                                                <FormHelperText >
                                                    {errors.category_id.message}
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
                >create</Button>
            </DialogActions>
        </Dialog >
    )
}
