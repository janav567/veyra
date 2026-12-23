import { Route, Routes } from "react-router-dom";
import { Layout } from "../components/layout";
import { ROUTES } from "../config/navigation";
import { AdaptPage } from "../features/adaptation";
import { DiscoverPage } from "../features/discovery";
import {
  ComparePage,
  MarketplacePage,
  ProductDetailPage,
} from "../features/marketplace";
import { ProfilePage } from "../features/profile";
import { TryOnPage } from "../features/try-on";
import { WardrobePage } from "../features/wardrobe";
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
          element={<MarketplacePage channel="shop" />}
        />
        <Route
          path={ROUTES.resale}
          element={<MarketplacePage channel="resale" />}
        />
        <Route
          path={ROUTES.rental}
          element={<MarketplacePage channel="rental" />}
        />
        <Route path={ROUTES.adapt} element={<AdaptPage />} />
        <Route path={ROUTES.wardrobe} element={<WardrobePage />} />
        <Route path={ROUTES.profile} element={<ProfilePage />} />
        <Route path={ROUTES.tryOn} element={<TryOnPage />} />
        <Route path={ROUTES.compare} element={<ComparePage />} />
        <Route path="/product/:id" element={<ProductDetailPage />} />
        <Route path={ROUTES.status} element={<StatusPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
