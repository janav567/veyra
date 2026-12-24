import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "../components/layout";
import { ROUTES } from "../config/navigation";
import { DiscoverPage } from "../features/discovery";
import { ComparePage } from "../features/marketplace";
import { ProfilePage } from "../features/profile";
import { TryOnPage } from "../features/try-on";
import HomePage from "../pages/HomePage";
import NotFoundPage from "../pages/NotFoundPage";
import StatusPage from "../pages/StatusPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path={ROUTES.home} element={<HomePage />} />
        <Route path={ROUTES.discover} element={<DiscoverPage />} />
        <Route
          path={ROUTES.shop}
          element={<Navigate to={`${ROUTES.discover}?route=new`} replace />}
        />
        <Route
          path={ROUTES.resale}
          element={
            <Navigate to={`${ROUTES.discover}?route=preowned`} replace />
          }
        />
        <Route
          path={ROUTES.rental}
          element={<Navigate to={`${ROUTES.discover}?route=rental`} replace />}
        />
        {/* Hide unfinished pages by redirecting to the main results board */}
        <Route
          path="/adapt"
          element={<Navigate to={ROUTES.discover} replace />}
        />
        <Route
          path="/wardrobe"
          element={<Navigate to={ROUTES.discover} replace />}
        />
        <Route
          path="/product/:id"
          element={<Navigate to={ROUTES.discover} replace />}
        />
        <Route path={ROUTES.profile} element={<ProfilePage />} />
        <Route path={ROUTES.tryOn} element={<TryOnPage />} />
        <Route path={ROUTES.compare} element={<ComparePage />} />
        <Route path={ROUTES.status} element={<StatusPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
