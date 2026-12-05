
import loadingLogo from "@/assets/anim/loadingLogo.json"
import { Box } from "@mui/material";
import { Lottie } from 'lottie-react';


const LoadingPage = () => {
    return (
        <Box
            sx={{
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                minHeight: '100vh',
                bgcolor: 'background.default',
            }}
        >
            <Lottie src={loadingLogo} loop autoplay style={{ width: 160, height: 160 }} />
        </Box>
    )
}
export default LoadingPage