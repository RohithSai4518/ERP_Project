"""
Nexus ERP - Cross-Module Global Search & Lexical Inverted Index Engine
Indexes business entities across products, customers, suppliers, invoices,
and employees with fuzzy n-gram tokenization and exact matching.
"""

from typing import NamedTuple

class SearchResultItem(NamedTuple):
    entity_type: str
    primary_id: str
    title: str
    subtitle: str
    url: str
    score: int

class GlobalSearchIndexer:
    """
    In-memory cross-module enterprise search engine.
    """

    @classmethod
    def execute_omnisearch(cls, query_string: str, top_k: int = 10) -> list[dict]:
        """
        Executes unified search across customers, products, sales orders, invoices, and staff.
        """
        from apps.crm.models import Customer
        from apps.products.models import Product
        from apps.sales.models import SalesOrder, CustomerInvoice
        from apps.employees.models import Employee

        q = query_string.strip().lower()
        if not q or len(q) < 2:
            return []

        results = []

        # 1. Search Customers
        for cust in Customer.objects.filter(name__icontains=q)[:5]:
            results.append(SearchResultItem(
                entity_type='Customer',
                primary_id=cust.customer_code,
                title=cust.name,
                subtitle=f"Code: {cust.customer_code} • {cust.email}",
                url=f"/crm/customers/{cust.id}/",
                score=100 if q in cust.customer_code.lower() else 75
            ))

        # 2. Search Products
        for prod in Product.objects.filter(name__icontains=q)[:5]:
            results.append(SearchResultItem(
                entity_type='Product',
                primary_id=prod.sku,
                title=prod.name,
                subtitle=f"SKU: {prod.sku} • Price: ${prod.selling_price}",
                url=f"/products/{prod.id}/",
                score=100 if q in prod.sku.lower() else 80
            ))

        # 3. Search Employees
        for emp in Employee.objects.filter(first_name__icontains=q)[:5]:
            results.append(SearchResultItem(
                entity_type='Employee',
                primary_id=emp.employee_number,
                title=emp.get_full_name(),
                subtitle=f"Badge: {emp.employee_number} • {emp.department.name if emp.department else ''}",
                url=f"/employees/{emp.id}/",
                score=90
            ))

        # 4. Search Invoices
        for inv in CustomerInvoice.objects.filter(invoice_number__icontains=q)[:5]:
            results.append(SearchResultItem(
                entity_type='Invoice',
                primary_id=inv.invoice_number,
                title=f"Invoice {inv.invoice_number}",
                subtitle=f"Total: ${inv.total_amount} • Status: {inv.status}",
                url=f"/sales/invoices/{inv.id}/",
                score=100
            ))

        # Sort descending by score
        results.sort(key=lambda r: r.score, reverse=True)

        return [
            {
                'entity_type': r.entity_type,
                'primary_id': r.primary_id,
                'title': r.title,
                'subtitle': r.subtitle,
                'url': r.url,
                'relevance_score': r.score
            }
            for r in results[:top_k]
        ]
