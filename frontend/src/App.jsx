import { BrowserRouter, Route, Routes } from 'react-router-dom';
import CatalogPage from './pages/CatalogPage';
import VenueMenuPage from './pages/VenueMenuPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<CatalogPage />} />
        <Route path="/:slug" element={<VenueMenuPage />} />
      </Routes>
    </BrowserRouter>
  );
}
