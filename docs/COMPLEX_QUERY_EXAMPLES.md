# Complex Query Examples

Your database now has a rich schema with relationships and sample data for testing complex queries!

## 📊 Database Schema Overview

### Tables
- **users** (10 records) - Customer information
- **products** (10 records) - Product catalog
- **orders** (10 records) - Order history
- **departments** (6 records) - Company departments
- **employees** (15 records) - Employee data with salaries
- **categories** (10 records) - Product categories with hierarchy
- **sales_transactions** (18 records) - Detailed sales data
- **product_reviews** (10 records) - Customer reviews and ratings
- **inventory_movements** (10 records) - Stock movements
- **customer_analytics** (18 records) - Time-series metrics

### Views (Pre-built Complex Queries)
- **sales_summary** - Sales metrics by product
- **department_summary** - Department statistics
- **top_customers** - Customer spending analysis

---

## 🎯 Complex Query Examples to Test

### Basic Queries

```bash
# Show all users
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me all users"}'

# Show all products
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me all products"}'
```

---

### Aggregation Queries

```bash
# Total revenue from all sales
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "what is the total revenue from all sales"}'

# Average employee salary
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "what is the average employee salary"}'

# Count employees by department
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "how many employees are in each department"}'

# Total products sold by category
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me total products sold by category"}'
```

---

### JOIN Queries

```bash
# Show employees with their department names
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me employees with their department names"}'

# Products with their reviews
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me products with their reviews"}'

# Sales transactions with customer names
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me sales transactions with customer names"}'

# Orders with user information
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me orders with user information"}'
```

---

### Filtering & Sorting

```bash
# Employees earning more than 100k
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me employees earning more than 100000"}'

# Top 5 highest paid employees
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me the top 5 highest paid employees"}'

# Products with 5 star ratings
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me products with 5 star ratings"}'

# Most expensive products
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me the most expensive products"}'
```

---

### Date-Based Queries

```bash
# Sales in October 2025
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me sales in October 2025"}'

# Employees hired after 2020
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me employees hired after 2020"}'

# Recent product reviews
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me recent product reviews"}'
```

---

### Advanced Aggregations (GROUP BY & HAVING)

```bash
# Total sales revenue by product
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me total sales revenue by product"}'

# Average salary by department
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "what is the average salary by department"}'

# Customers who spent more than 500 dollars
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me customers who spent more than 500 dollars"}'

# Products with more than 2 reviews
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me products with more than 2 reviews"}'
```

---

### Complex Multi-Table JOINs

```bash
# Show sales with product names and customer names
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me sales with product names and customer names"}'

# Employees with their department budget
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me employees with their department budget"}'

# Top rated products with total sales
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me top rated products with total sales"}'
```

---

### Using Pre-built Views

```bash
# Sales summary (view)
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me the sales summary"}'

# Department summary (view)
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me the department summary"}'

# Top customers (view)
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "who are the top customers"}'
```

---

### Statistical Queries

```bash
# Calculate average product rating
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "what is the average product rating"}'

# Show product with highest average rating
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "which product has the highest average rating"}'

# Total discount given in sales
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "what is the total discount given in sales"}'
```

---

### Inventory & Stock Queries

```bash
# Current product stock levels
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me current product stock levels"}'

# Products with low stock (less than 100)
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me products with stock less than 100"}'

# Recent inventory movements
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me recent inventory movements"}'
```

---

### Business Intelligence Queries

```bash
# Which department has the highest total salary cost
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "which department has the highest total salary cost"}'

# Best selling product by revenue
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "what is the best selling product by revenue"}'

# Most active customers (by order count)
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "who are the most active customers"}'

# Products with highest profit margins
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer y@^7u9UUh8988" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me products with no discounts"}'
```

---

## 🧪 Testing Tips

1. **Start Simple**: Test basic queries first to ensure the system is working
2. **Progressive Complexity**: Gradually move to more complex queries
3. **Verify Results**: Check that the generated SQL makes sense
4. **Edge Cases**: Try queries that might not have data (e.g., "employees in Antarctica")
5. **Natural Variations**: Try different phrasings of the same question

## 📈 Expected Capabilities

The AI should be able to handle:
- ✅ SELECT with WHERE clauses
- ✅ JOIN operations (INNER, LEFT, RIGHT)
- ✅ Aggregations (COUNT, SUM, AVG, MIN, MAX)
- ✅ GROUP BY and HAVING clauses
- ✅ ORDER BY and LIMIT
- ✅ Date/time filtering
- ✅ Subqueries (basic)
- ✅ Multiple conditions with AND/OR
- ✅ LIKE pattern matching
- ✅ View queries

## 🔍 Troubleshooting

If a query fails:
1. Check the generated SQL in the response
2. Verify the table/column names exist
3. Try rephrasing the question more explicitly
4. Check for typos in natural language query
5. Ensure relationships between tables are clear in your question

---

**Database Ready!** Try any of these queries or create your own natural language questions!
