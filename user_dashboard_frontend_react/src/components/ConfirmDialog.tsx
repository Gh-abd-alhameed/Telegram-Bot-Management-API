import { Button, Dialog, DialogActions, DialogContent, DialogTitle, Typography } from "@mui/material"


interface ConfirmDialogProps {
    handleClose: any
    open: boolean
    Title: string | React.ComponentType
    Desc: string | React.ComponentType
    funConfirm: any
    loading: boolean
    btnConfirmText: string
    btnConfirmColor: "primary" | "inherit" | "secondary" | "success" | "error" | "info" | "warning"
}

const ConfirmDialog = ({ handleClose = () => { }, open = false, Title = "Confirm", Desc = "", funConfirm, loading = false, btnConfirmText = "send", btnConfirmColor = "primary" }: ConfirmDialogProps) => {
    return (
        <Dialog
            fullWidth={true}
            scroll='paper'
            open={open}
            onClose={() => {
                if (loading) {
                    return
                }
                handleClose(false)
            }}
        >
            <DialogTitle>
                {
                    typeof Title == "string" ? Title : (<Title />)
                }
            </DialogTitle>
            <DialogContent
            >
                {
                    (typeof Desc == "string") ? (
                        <Typography variant="caption" noWrap={true} component="div">
                            {Desc}
                        </Typography>
                    ) : (<Desc />)
                }

            </DialogContent>
            <DialogActions>
                <Button
                    color='secondary'
                    disabled={loading}
                    loading={loading}
                    onClick={() => handleClose(false)}>Cancel</Button>
                <Button
                    color={btnConfirmColor}
                    disabled={loading}
                    loading={loading}
                    onClick={funConfirm}
                >{btnConfirmText}</Button>
            </DialogActions>
        </Dialog>
    )
}

export default ConfirmDialog