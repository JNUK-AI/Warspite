// All amounts are cents. A negative item is a refund.
fn subtotal(items: [int]) -> int {
  var sum = 0;
  for item in items {
    sum = sum + item;
  }
  return sum;
}

fn shipping(items: [int], member: bool) -> int {
  let total = subtotal(items);
  if total <= 0 || member || total >= 5000 {
    return 0;
  }
  return 495;
}
