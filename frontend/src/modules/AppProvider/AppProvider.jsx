import React, { useEffect, useState } from "react";
import { getCategories } from "../components/Sidebar/apiSidebar";
import { createPages } from "./utilsAppProvider";
import { getUser, getProducts } from "./apiAppProvider";
import { getRates } from "./apiRates";
import { getProfile } from "../pages/ProfilePage/apiProfilePage";
import { CURRENCIES } from "../../utils/currency";

export const AppContext = React.createContext();

function AppProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isAuthenticated, setIsAuthenticated] = useState(null);
  const [profile, setProfile] = useState("");
  const [categories, setCategories] = useState([]);
  const [currentCategorySlug, setCurrentCategorySlug] = useState("");
  const [currentCategory, setCurrentCategory] = useState(null);
  const [openCatalog, setOpenCatalog] = useState(false);
  const [openUserMenu, setOpenUserMenu] = useState(false);
  const [productsCount, setProductsCount] = useState(0);
  const [productsOrdering, setProductsOrdering] = useState("price");
  const [reviewsOrdering, setReviewsOrdering] = useState("created_at");
  const [products, setProducts] = useState([]);
  const [favorites, setFavorites] = useState([]);
  const [cart, setCart] = useState({
    cart_products: [],
    total_quantity: 0,
    total_price: 0,
  });
  const pageSize = 10;
  const [currentPage, setCurrentPage] = useState(1);
  const [pages, setPages] = useState([1]);
  const [searchInput, setSearchInput] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [priceMin, setPriceMin] = useState("");
  const [priceMax, setPriceMax] = useState("");
  const [brandIds, setBrandIds] = useState([]);
  const [rates, setRates] = useState({ base: "RUB", rates: {} });
  const [currency, setCurrency] = useState(() => {
    const saved = window.localStorage.getItem("currency");
    return CURRENCIES.includes(saved) ? saved : "RUB";
  });

  const applySearch = () => {
    setAppliedSearch(searchInput.trim());
    setCurrentPage(1);
    setCurrentCategory(null);
    setCurrentCategorySlug("");
    setPriceMin("");
    setPriceMax("");
    setBrandIds((prev) => (prev.length === 0 ? prev : []));
  };

  const contextObject = {
    user,
    isAuthenticated,
    profile,
    categories,
    currentCategorySlug,
    currentCategory,
    openCatalog,
    openUserMenu,
    productsCount,
    productsOrdering,
    reviewsOrdering,
    products,
    favorites,
    cart,
    currentPage,
    pageSize,
    pages,
    searchInput,
    appliedSearch,
    priceMin,
    priceMax,
    brandIds,
    rates,
    currency,

    setUser,
    setIsAuthenticated,
    setProfile,
    setCategories,
    setCurrentCategorySlug,
    setCurrentCategory,
    setOpenCatalog,
    setOpenUserMenu,
    setProductsCount,
    setProductsOrdering,
    setReviewsOrdering,
    setProducts,
    setFavorites,
    setCart,
    setCurrentPage,
    setPages,
    setSearchInput,
    setAppliedSearch,
    setPriceMin,
    setPriceMax,
    setBrandIds,
    setRates,
    setCurrency,
    applySearch,
  };

  useEffect(() => {
    getUser(setUser, setIsAuthenticated);
    getCategories(setCategories);
    getRates(setRates);
  }, []);

  useEffect(() => {
    window.localStorage.setItem("currency", currency);
  }, [currency]);

  useEffect(() => {
    isAuthenticated && getProfile(setProfile);
  }, [isAuthenticated]);

  useEffect(() => {
    createPages(productsCount, pageSize, setPages);
  }, [productsCount]);

  useEffect(() => {
    setCurrentCategory(
      categories.find((category) => category.slug === currentCategorySlug) ??
        null,
    );
  }, [categories, currentCategorySlug]);

  useEffect(() => {
    getProducts(
      {
        page: currentPage,
        pageSize,
        ordering: productsOrdering,
        search: appliedSearch,
        categoryId: currentCategory?.id,
        priceMin,
        priceMax,
        brandIds,
      },
      { setProducts, setProductsCount },
    );
  }, [
    appliedSearch,
    currentPage,
    productsOrdering,
    currentCategory?.id,
    priceMin,
    priceMax,
    brandIds,
  ]);

  return (
    <>
      <AppContext.Provider value={contextObject}>
        {children}
      </AppContext.Provider>
    </>
  );
}

export default AppProvider;
