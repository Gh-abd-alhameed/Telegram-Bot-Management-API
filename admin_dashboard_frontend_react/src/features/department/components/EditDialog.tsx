import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { useEffect, useState } from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"
import { useDepartment, useEditDepartment } from "@/features/department/hooks/useDepartments"



interface EditDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}


export const EditDialog = ({ open = false, handleClose = () => { }, rowId }: EditDialogProps) => {
    const dispatch = useDispatch()
    const { data: dataApi, isPending: isPendingScope, isError } = useDepartment(rowId)
    const { mutate, isPending } = useEditDepartment()
    const [data, setData] = useState({
        name: {
            field: {
                value: "",
                pattern: ""
            },
            error: {
                status: true,
                msg: "required"
            }
        },
        code: {
            field: {
                value: "",
                pattern: /^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$/,
            },
            error: {
                status: true,
                msg: "required"
            }
        },
        note: {
            field: {
                value: "",
                pattern: "",
            },
            error: {
                status: false,
                msg: ""
            }
        },
        is_protected: {
            field: {
                value: false,
                pattern: "",
            },
            error: {
                status: false,
                msg: ""
            }
        }
    })
    useEffect(() => {
        // تفقد بنية الرد لديك (سواء كانت dataApi.data أو dataApi مباشرة)
        const department = dataApi?.data;
        if (department) {
            setData({
                name: {
                    field: { value: department.name ?? "", pattern: "" },
                    // بما أن البيانات قادمة من السيرفر فهي معبأة مسبقاً، لذا status = false
                    error: { status: false, msg: "" },
                },
                code: {
                    field: {
                        value: department.code ?? "",
                        pattern: /^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$/,
                    },
                    error: { status: false, msg: "" },
                },
                note: {
                    field: {
                        value: department.note ?? "",
                        pattern: "",
                    },
                    error: { status: false, msg: "" },
                },
                is_protected: {
                    field: { value: Boolean(department.is_protected), pattern: "" },
                    error: { status: false, msg: "" },
                },
            });
        }
    }, [dataApi]);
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
    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!rowId || data.name.error.status || data.code.error.status || data.name.field.value.length <= 0 || data.code.field.value.length <= 0) return
        // إطلاق الطلب وتمرير المدخلات
        mutate({
            id: dataApi?.data?.id as number,
            name: data.name.field.value,
            code: data.code.field.value,
            note: data.note.field.value,
            is_protected: data.is_protected.field.value,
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
        >
            <DialogTitle>Edit</DialogTitle>
            <DialogContent>
                <Grid component={"form"} onSubmit={handleSubmit} container size={12} sx={{
                    pt: 1
                }}>
                    <Grid size={12}>
                        <FormControl error={data.name.error.status} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-name">name</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-name"
                                error={data.name.error.status}
                                value={data.name.field.value}
                                disabled={isPendingScope || isPending}
                                inputProps={{ dir: "auto" }}
                                fullWidth
                                size="small"
                                label="name"
                                required
                                onChange={(e) => {
                                    e.defaultPrevented

                                    if (e.target.value.length > 0) {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                name: {
                                                    field: {
                                                        ...pre.name.field,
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
                                                name: {
                                                    field: {
                                                        ...pre.name.field,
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
                                data.name.error.status && (
                                    <FormHelperText error id="name-error" sx={{

                                    }}>
                                        {data.name.error.msg}
                                    </FormHelperText>
                                )
                            }
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={data.code.error.status} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-code">code</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-code"
                                error={data.code.error.status}
                                value={data.code.field.value}
                                disabled={isPendingScope || isPending}
                                inputProps={{ dir: "auto" }}
                                fullWidth
                                size="small"
                                label="code"
                                required
                                onChange={(e) => {
                                    e.defaultPrevented
                                    const pattern = new RegExp(data.code.field.pattern)
                                    if (pattern.test(e.target.value)) {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                code: {
                                                    field: {
                                                        ...pre.code.field,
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
                                                code: {
                                                    field: {
                                                        ...pre.code.field,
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
                                data.code.error.status && (
                                    <FormHelperText error id="code-error" sx={{

                                    }}>
                                        {data.code.error.msg}
                                    </FormHelperText>
                                )
                            }
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={data.note.error.status} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-note">note</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-note"
                                error={data.note.error.status}
                                value={data.note.field.value}
                                disabled={isPending}
                                inputProps={{ dir: "auto" }}
                                fullWidth
                                size="small"
                                label="note"
                                onChange={(e) => {
                                    e.defaultPrevented
                                    setData((pre) => {
                                        return {
                                            ...pre,
                                            note: {
                                                field: {
                                                    ...pre.note.field,
                                                    value: e.target.value
                                                },
                                                error: {
                                                    status: false,
                                                    msg: ""
                                                }
                                            }
                                        }
                                    })
                                }}
                            />
                            {
                                data.note.error.status && (
                                    <FormHelperText error id="note-error" sx={{

                                    }}>
                                        {data.note.error.msg}
                                    </FormHelperText>
                                )
                            }
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-protected">protected</InputLabel>
                            <Select
                                disabled={isPendingScope || isPending}
                                labelId="demo-select-small-protected"
                                id="demo-select-small-protected"
                                value={data.is_protected.field.value}

                                label="protected"
                                onChange={(e) => {
                                    setData((pre) => {
                                        return {
                                            ...pre,
                                            is_protected: {
                                                field: {
                                                    ...pre.is_protected.field,
                                                    value: e.target.value as boolean
                                                },
                                                error: {
                                                    status: false,
                                                    msg: ""
                                                }
                                            }
                                        }
                                    })
                                }}
                            >
                                <MenuItem value={"true"}>
                                    true
                                </MenuItem>
                                <MenuItem value={"false"}>
                                    false
                                </MenuItem>
                            </Select>
                        </FormControl>
                    </Grid>
                </Grid>
            </DialogContent>
            <DialogActions>
                <Button onClick={() => handleClose(false)}>Cancel</Button>
                <Button
                    type="submit"
                    disabled={data.name.error.status || data.code.error.status || data.name.field.value.length <= 0 || data.code.field.value.length <= 0}
                    loading={isPendingScope || isPending}
                    onClick={handleSubmit}
                >Save</Button>
            </DialogActions>
        </Dialog>
    )
}