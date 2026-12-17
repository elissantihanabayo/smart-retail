from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import Category, Customer, Product, Supplier
from core.models import Business, BusinessSetting
from finance.models import Expense, ExpenseCategory
from operations.models import Purchase, Sale


class BusinessFlowTests(TestCase):
    """End-to-end inventory, purchasing, POS, returns and reporting flows."""

    @classmethod
    def setUpTestData(cls):
        cls.business = Business.objects.create(name='Flow Test Business', currency='RWF')
        BusinessSetting.objects.create(business=cls.business)
        User = get_user_model()
        cls.owner = User.objects.create_user(
            username='flowowner', password='TestPass@123', role='owner',
            business=cls.business, is_staff=True, is_superuser=True,
        )
        cls.category = Category.objects.create(business=cls.business, name='Test Category')
        cls.supplier = Supplier.objects.create(business=cls.business, name='Test Supplier')
        cls.customer = Customer.objects.create(business=cls.business, name='Test Customer')
        cls.walkin = Customer.objects.create(
            business=cls.business, name='Walk-in Customer', is_walk_in=True,
        )
        cls.product = Product.objects.create(
            business=cls.business, category=cls.category, supplier=cls.supplier,
            name='Test Widget', sku='TEST-001', purchase_price=Decimal('100'),
            selling_price=Decimal('150'), unit_name='piece', pack_name='box',
            units_per_pack=10, minimum_stock=5, stock_quantity=0,
            average_cost=Decimal('100'),
        )
        cls.expense_category = ExpenseCategory.objects.create(
            business=cls.business, name='Rent',
        )

    def setUp(self):
        self.client.force_login(self.owner)

    def _create_purchase(self):
        response = self.client.post(reverse('purchase_create'), {
            'supplier': self.supplier.pk,
            'purchase_date': '2026-12-08',
            'status': 'draft',
            'discount_amount': '0',
            'additional_costs': '0',
            'notes': 'Test purchase',
            'product_id[]': [str(self.product.pk)],
            'packs[]': ['2'],
            'pieces[]': ['5'],
            'unit_cost[]': ['100'],
        })
        purchase = Purchase.objects.get(business=self.business)
        self.assertRedirects(response, reverse('purchase_detail', args=[purchase.pk]))
        self.assertEqual(purchase.items.get().quantity_total, 25)
        self.assertEqual(purchase.total_amount, Decimal('2500.00'))
        return purchase

    def test_purchase_receive_updates_stock_and_average_cost(self):
        purchase = self._create_purchase()
        response = self.client.get(reverse('purchase_receive', args=[purchase.pk]))
        self.assertRedirects(response, reverse('purchase_detail', args=[purchase.pk]))
        self.product.refresh_from_db()
        purchase.refresh_from_db()
        self.assertEqual(purchase.status, 'received')
        self.assertEqual(self.product.stock_quantity, 25)
        self.assertEqual(self.product.average_cost, Decimal('100.0000'))

    def test_pos_cash_sale_updates_stock_totals_and_profit(self):
        purchase = self._create_purchase()
        self.client.get(reverse('purchase_receive', args=[purchase.pk]))

        response = self.client.post(reverse('pos'), {
            'product_id[]': [str(self.product.pk)],
            'packs[]': ['1'],
            'pieces[]': ['2'],
            'price[]': ['150'],
            'customer_id': '',
            'discount_amount': '20',
            'amount_paid': '1780',
            'payment_method': 'cash',
            'notes': 'Test sale',
        })
        sale = Sale.objects.get(business=self.business)
        self.assertRedirects(response, reverse('sale_detail', args=[sale.pk]))
        self.assertEqual(sale.total_amount, Decimal('1780.00'))
        self.assertEqual(sale.amount_paid, Decimal('1780.00'))
        self.assertEqual(sale.payment_status, 'paid')
        self.assertEqual(sale.cost_of_goods, Decimal('1200.00'))
        self.assertEqual(sale.gross_profit, Decimal('580.00'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 13)

    def test_pos_blocks_sale_when_stock_is_insufficient(self):
        response = self.client.post(reverse('pos'), {
            'product_id[]': [str(self.product.pk)],
            'packs[]': ['0'],
            'pieces[]': ['1'],
            'price[]': ['150'],
            'customer_id': '',
            'discount_amount': '0',
            'amount_paid': '150',
            'payment_method': 'cash',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Not enough stock')
        self.assertFalse(Sale.objects.exists())
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 0)

    def test_credit_sale_payment_and_return_flow(self):
        purchase = self._create_purchase()
        self.client.get(reverse('purchase_receive', args=[purchase.pk]))

        self.client.post(reverse('pos'), {
            'product_id[]': [str(self.product.pk)],
            'packs[]': ['0'],
            'pieces[]': ['3'],
            'price[]': ['150'],
            'customer_id': str(self.customer.pk),
            'discount_amount': '0',
            'amount_paid': '100',
            'payment_method': 'credit',
        })
        sale = Sale.objects.get(business=self.business)
        self.assertEqual(sale.total_amount, Decimal('450.00'))
        self.assertEqual(sale.payment_status, 'partial')

        self.client.post(reverse('sale_add_payment', args=[sale.pk]), {
            'amount': '350', 'method': 'cash',
        })
        sale.refresh_from_db()
        self.assertEqual(sale.payment_status, 'paid')

        stock_before = Product.objects.get(pk=self.product.pk).stock_quantity
        self.client.post(reverse('sale_return', args=[sale.pk]), {
            'reason': 'Test return', 'refund_amount': '450',
        })
        sale.refresh_from_db()
        self.assertEqual(sale.status, 'returned')
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, stock_before + 3)

        # A second return must not restock the product again.
        self.client.post(reverse('sale_return', args=[sale.pk]), {
            'reason': 'Duplicate return', 'refund_amount': '450',
        })
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, stock_before + 3)

    def test_stock_adjustment_changes_stock(self):
        response = self.client.post(reverse('adjustment_create'), {
            'product': self.product.pk,
            'reason': 'damage',
            'quantity_change': '5',
            'note': 'Opening count',
        })
        self.assertRedirects(response, reverse('inventory_list'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)

    def test_expense_can_be_recorded(self):
        response = self.client.post(reverse('expense_create'), {
            'category': self.expense_category.pk,
            'description': 'Office rent',
            'amount': '500',
            'expense_date': '2026-12-08',
            'payment_method': 'cash',
            'notes': '',
        })
        self.assertRedirects(response, reverse('expenses_list'))
        self.assertTrue(
            Expense.objects.filter(business=self.business, description='Office rent').exists()
        )

    def test_purchase_payment_is_applied(self):
        purchase = self._create_purchase()
        response = self.client.post(reverse('purchase_add_payment', args=[purchase.pk]), {
            'amount': '500',
            'payment_date': '2026-12-08',
            'method': 'cash',
            'reference': '',
            'note': '',
        })
        self.assertRedirects(response, reverse('purchase_detail', args=[purchase.pk]))
        purchase.refresh_from_db()
        self.assertEqual(purchase.amount_paid, Decimal('500.00'))

    def test_report_and_insight_pages_render(self):
        for name in [
            'dashboard', 'reports_home', 'sales_report', 'inventory_report',
            'profit_loss_report', 'outstanding_report', 'insights_home',
            'restocking_list', 'notifications', 'audit_logs', 'settings', 'backups',
        ]:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
