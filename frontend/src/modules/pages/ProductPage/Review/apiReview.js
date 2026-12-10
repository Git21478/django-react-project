import api from "../../../../api";
import { getReviews } from "../apiProductPage";

export const createReview = (
  e,
  product_id,
  reviewsOrdering,
  setReviews,
  title,
  content,
  rating,
  pagination = {},
) => {
  e.preventDefault();
  api
    .post(`products/${product_id}/reviews/`, {
      title: title.value,
      content: content.value,
      rating: rating.value,
    })
    .then(() => {
      getReviews(
        product_id,
        reviewsOrdering,
        setReviews,
        pagination.setReviewsCount,
        1,
        false,
      );
      pagination.setReviewsPage?.(1);
    })
    .catch((error) => {
      console.error(error);
      const detail = error.response?.data?.detail;
      alert(detail || "Не удалось опубликовать отзыв");
    })
    .finally(() => {
      title.clear();
      content.clear();
      rating.clear();
    });
};

export const deleteReview = (
  review,
  reviewsOrdering,
  setReviews,
  setReviewsCount,
  setReviewsPage,
) => {
  api
    .delete(`products/reviews/${review.id}/`)
    .then(() => {
      getReviews(
        review.product_id,
        reviewsOrdering,
        setReviews,
        setReviewsCount,
        1,
        false,
      );
      setReviewsPage?.(1);
    })
    .catch((error) => console.error(error));
};
