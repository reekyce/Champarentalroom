
import { BrowserRouter, Routes, Route } from "react-router-dom";

import PublicDirectory from "./pages/PublicDirectory";
import BusinessDetails from "./pages/BusinessDetails";

import "./App.css";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public business directory */}
        <Route path="/" element={<PublicDirectory />} />

        {/* Individual business profile */}
        <Route
          path="/business/:id"
          element={<BusinessDetails />}
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
