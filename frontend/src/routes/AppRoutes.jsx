import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "../components/layout";
import { ROUTES } from "../config/navigation";
import { DiscoverPage } from "../features/discovery";
import AnalyzePage from "../features/discovery/AnalyzePage";
import ConfirmPage from "../features/discovery/ConfirmPage";
import { JourneyGuard } from "../features/journey/JourneyContext";
import { ComparePage } from "../features/marketplace";
import DecisionPage from "../features/marketplace/DecisionPage";
import { ProfilePage } from "../features/profile";
import { TryOnPage } from "../features/try-on";
import HomePage from "../pages/HomePage";
import NotFoundPage from "../pages/NotFoundPage";
import StatusPage from "../pages/StatusPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        {/* Ordered 7-stage journey: / -> /analyze -> /confirm -> /profile -> /discover -> /compare -> /decision */}
        <Route path={ROUTES.home} element={<HomePage />} />
        <Route path={ROUTES.analyze} element={<AnalyzePage />} />
        <Route
          path={ROUTES.confirm}
          element={
            <JourneyGuard>
              <ConfirmPage />
            </JourneyGuard>
          }
        />
        <Route
          path={ROUTES.profile}
          element={
            <JourneyGuard>
              <ProfilePage />
            </JourneyGuard>
          }
        />
        <Route
          path={ROUTES.discover}
          element={
            <JourneyGuard>
              <DiscoverPage />
            </JourneyGuard>
          }
        />
        <Route
          path={ROUTES.compare}
          element={
            <JourneyGuard>
              <ComparePage />
            </JourneyGuard>
          }
        />
        <Route
          path={ROUTES.decision}
          element={
            <JourneyGuard>
              <DecisionPage />
            </JourneyGuard>
          }
        />

        {/* Legacy routes redirect through the guard */}
        <Route
          path={ROUTES.shop}
          element={
            <JourneyGuard>
              <Navigate to={`${ROUTES.discover}?route=new`} replace />
            </JourneyGuard>
          }
        />
        <Route
          path={ROUTES.resale}
          element={
            <JourneyGuard>
              <Navigate to={`${ROUTES.discover}?route=preowned`} replace />
            </JourneyGuard>
          }
        />
        <Route
          path={ROUTES.rental}
          element={
            <JourneyGuard>
              <Navigate to={`${ROUTES.discover}?route=rental`} replace />
            </JourneyGuard>
          }
        />
        <Route
          path="/adapt"
          element={
            <JourneyGuard>
              <Navigate to={`${ROUTES.discover}?route=own`} replace />
            </JourneyGuard>
          }
        />
        <Route
          path="/wardrobe"
          element={
            <JourneyGuard>
              <Navigate to={ROUTES.discover} replace />
            </JourneyGuard>
          }
        />
        <Route
          path="/product/:id"
          element={
            <JourneyGuard>
              <Navigate to={ROUTES.discover} replace />
            </JourneyGuard>
          }
        />

        {/* Footer utility routes */}
        <Route path={ROUTES.tryOn} element={<TryOnPage />} />
        <Route path={ROUTES.status} element={<StatusPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
