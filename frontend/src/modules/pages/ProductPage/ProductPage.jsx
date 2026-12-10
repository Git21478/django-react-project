import styles from "./ProductPage.module.css";
import { useState, useEffect, useContext } from "react";
import { Link, useParams } from "react-router-dom";
import { getProductPageProduct, getReviews } from "./apiProductPage";
import ReviewCreation from "./ReviewCreation/ReviewCreation";
import Review from "./Review/Review";
import { AppContext } from "../../AppProvider/AppProvider";
import PageTemplate from "../../PageTemplate/PageTemplate";
import ReviewSortBar from "./ReviewSortBar/ReviewSortBar";
import ProductPageProduct from "./ProductPageProduct/ProductPageProduct";

function ProductPage() {
  const [pageTitle, setPageTitle] = useState("Товар");
  document.title = `${pageTitle} | Магазин`;
  const appData = useContext(AppContext);
  const productPageProductId = useParams().product_id;
  const [category, setCategory] = useState("");
  const [productPageProduct, setProductPageProduct] = useState("");
  const [reviews, setReviews] = useState([]);
  const [reviewsCount, setReviewsCount] = useState(0);
  const [reviewsPage, setReviewsPage] = useState(1);

  useEffect(() => {
    getProductPageProduct(productPageProductId, setProductPageProduct);
  }, [productPageProductId, reviewsCount]);

  useEffect(() => {
    setReviewsPage(1);
    getReviews(
      productPageProductId,
      appData.reviewsOrdering,
      setReviews,
      setReviewsCount,
      1,
      false,
    );
  }, [productPageProductId, appData.reviewsOrdering]);

  useEffect(() => {
    appData.categories &&
      productPageProduct.category &&
      setCategory(
        appData.categories.find(
          (category1) => category1.id === productPageProduct.category,
        ),
      );
  }, [appData.categories, productPageProduct]);

  useEffect(() => {
    productPageProduct && setPageTitle(productPageProduct.name);
  }, [productPageProduct]);

  return (
    <PageTemplate>
      <div className={styles.product_page_wrapper}>
        <div>
          {category && (
            <>
              <Link to={`/catalog/${category.slug}`}>{category.name}</Link>{" "}
              {">"}{" "}
            </>
          )}
          {pageTitle}
        </div>

        <div>
          {productPageProduct && (
            <ProductPageProduct
              productPageProduct={productPageProduct}
              setProductPageProduct={setProductPageProduct}
            />
          )}
        </div>

        <div>
          <div className={styles.product_page_reviews_section}>
            <div>
              {appData.isAuthenticated ? (
                <ReviewCreation
                  product_id={productPageProductId}
                  reviewsOrdering={appData.reviewsOrdering}
                  setReviews={setReviews}
                  setReviewsCount={setReviewsCount}
                  setReviewsPage={setReviewsPage}
                />
              ) : (
                <p>
                  <Link to="/login">Войдите</Link>, чтобы оставить отзыв.
                </p>
              )}
            </div>

            <div className={styles.product_page_sorting_and_reviews_section}>
              <div>
                <ReviewSortBar
                  setReviewsOrdering={appData.setReviewsOrdering}
                />
              </div>

              <div>
                {reviews &&
                  reviews.map((review) => (
                    <Review
                      review={review}
                      userId={appData.user?.id}
                      reviewsOrdering={appData.reviewsOrdering}
                      setReviews={setReviews}
                      setReviewsCount={setReviewsCount}
                      setReviewsPage={setReviewsPage}
                      key={review.id}
                    />
                  ))}

                {reviews.length < reviewsCount && (
                  <button
                    onClick={() => {
                      const nextPage = reviewsPage + 1;
                      getReviews(
                        productPageProductId,
                        appData.reviewsOrdering,
                        setReviews,
                        setReviewsCount,
                        nextPage,
                        true,
                      );
                      setReviewsPage(nextPage);
                    }}
                  >
                    Показать ещё отзывы
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </PageTemplate>
  );
}

export default ProductPage;
