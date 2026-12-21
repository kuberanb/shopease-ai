/** The API accepts 1 to 99 of one product in a cart. */
export const MIN_QUANTITY = 1;
export const MAX_QUANTITY = 99;

/**
 * The quantity to send when adding. The API's PUT /cart/items/{id} SETS the quantity,
 * it does not add, so "add 2" means "current quantity + 2", never more than 99.
 */
export function nextQuantity(current: number, adding: number): number {
  return Math.min(Math.max(current, 0) + Math.max(adding, 0), MAX_QUANTITY);
}
