import api from "../../../api";

export const getProductPageProduct = (
  productPageProductId,
  setProductPageProduct,
) => {
  api
    .get(`products/${productPageProductId}/`)
    .then((res) => {
      setProductPageProduct(res.data);
    })
    .catch((error) => console.error(error));
};

export const getReviews = (
  productPageProductId,
  reviewsOrdering,
  setReviews,
  setReviewsCount,
  page = 1,
  append = false,
) => {
  return api
    .get(
      `products/${productPageProductId}/reviews/?ordering=${reviewsOrdering}&page=${page}`,
    )
    .then((res) => {
      const results = res.data.results;
      setReviews((prev) => (append ? [...prev, ...results] : results));
      if (setReviewsCount) {
        setReviewsCount(res.data.count);
      }
    })
    .catch((error) => console.error(error));
};
