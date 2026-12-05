
import loadingLogo from "@/assets/anim/loadingLogo.json"
import { Box } from "@mui/material";
import { Lottie } from 'lottie-react';


const LoadingPageDashboard = () => {
    return (
        <Box
            sx={{
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                minHeight: '100%',
                bgcolor: 'background.default',
            }}
        >
            <Lottie src={loadingLogo} loop autoplay style={{ width: 160, height: 160 }} />
        </Box>
    )
}
export default LoadingPageDashboard