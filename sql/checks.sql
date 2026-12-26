-- SQL01 | Customer count
SELECT COUNT(*) AS value FROM customers;
-- SQL02 | Product count
SELECT COUNT(*) AS value FROM products;
-- SQL03 | Order count
SELECT COUNT(*) AS value FROM orders;
-- SQL04 | Orphan order customers
SELECT COUNT(*) AS value FROM orders o LEFT JOIN customers c ON c.id=o.customer_id WHERE c.id IS NULL;
-- SQL05 | Orphan order items
SELECT COUNT(*) AS value FROM order_items i LEFT JOIN orders o ON o.id=i.order_id LEFT JOIN products p ON p.sku=i.sku WHERE o.id IS NULL OR p.sku IS NULL;
-- SQL06 | Order total mismatch (integer cents)
SELECT COUNT(*) AS value FROM orders o LEFT JOIN (SELECT order_id,SUM(quantity*unit_price_cents) AS sum_cents FROM order_items GROUP BY order_id) i ON i.order_id=o.id WHERE i.sum_cents IS NULL OR o.total_cents<>i.sum_cents;
-- SQL07 | Nonpositive item quantity
SELECT COUNT(*) AS value FROM order_items WHERE quantity<=0;
-- SQL08 | Negative or excess stock
SELECT COUNT(*) AS value FROM products WHERE stock<0 OR stock>initial_stock;
-- SQL09 | Inventory conservation excluding cancelled orders
SELECT COUNT(*) AS value FROM products p LEFT JOIN (SELECT i.sku,SUM(i.quantity) AS reserved FROM order_items i JOIN orders o ON o.id=i.order_id WHERE o.status<>'CANCELLED' GROUP BY i.sku) r ON r.sku=p.sku WHERE p.stock<>p.initial_stock-COALESCE(r.reserved,0);
-- SQL10 | Duplicate customer idempotency keys
SELECT COUNT(*) AS value FROM (SELECT customer_id,idem_key FROM orders GROUP BY customer_id,idem_key HAVING COUNT(*)>1) duplicates;
-- SQL11 | Duplicate order-SKU pairs
SELECT COUNT(*) AS value FROM (SELECT order_id,sku FROM order_items GROUP BY order_id,sku HAVING COUNT(*)>1) duplicates;
-- SQL12 | Missing lifecycle events
SELECT COUNT(*) AS value FROM orders o LEFT JOIN order_events e ON e.order_id=o.id WHERE e.id IS NULL;
-- SQL13 | Current state missing from latest event
SELECT COUNT(*) AS value FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_events e WHERE e.order_id=o.id AND e.status=o.status AND e.occurred_at=o.updated_at);
-- SQL14 | Seeded pending orders
SELECT COUNT(*) AS value FROM orders WHERE status='PENDING';
-- SQL15 | Total active order value in cents
SELECT COALESCE(SUM(total_cents),0) AS value FROM orders WHERE status<>'CANCELLED';
-- SQL16 | Distinct customers with non-cancelled orders
SELECT COUNT(DISTINCT customer_id) AS value FROM orders WHERE status<>'CANCELLED';
-- SQL17 | After cancellation: inventory conservation
SELECT COUNT(*) AS value FROM products p LEFT JOIN (SELECT i.sku,SUM(i.quantity) AS reserved FROM order_items i JOIN orders o ON o.id=i.order_id WHERE o.status<>'CANCELLED' GROUP BY i.sku) r ON r.sku=p.sku WHERE p.stock<>p.initial_stock-COALESCE(r.reserved,0);
-- SQL18 | After replay: number of newly created orders
SELECT COUNT(*)-5 AS value FROM orders;
-- SQL19 | After multi-item create: totals reconcile for all orders
SELECT COUNT(*) AS value FROM orders o JOIN (SELECT order_id,SUM(quantity*unit_price_cents) AS sum_cents FROM order_items GROUP BY order_id) i ON o.id=i.order_id WHERE o.total_cents<>i.sum_cents;
-- SQL20 | After cancel: order and newest event agree
SELECT COUNT(*) AS value FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_events e WHERE e.order_id=o.id AND e.status=o.status AND e.occurred_at=o.updated_at);
