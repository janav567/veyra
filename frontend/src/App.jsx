import { BrowserRouter } from "react-router-dom";
import { JourneyProvider } from "./features/journey/JourneyContext";
import { AppRoutes } from "./routes/AppRoutes";

export default function App() {
  return (
    <BrowserRouter>
      <JourneyProvider>
        <AppRoutes />
      </JourneyProvider>
    </BrowserRouter>
  );
}
