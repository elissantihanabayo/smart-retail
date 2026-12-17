
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import Business, BusinessSetting
from catalog.models import Category, Product, Supplier, Customer
from finance.models import ExpenseCategory

class Command(BaseCommand):
    help = 'Seed SmartRetail initial data (owner, business, sample categories)'

    def handle(self, *args, **options):
        User = get_user_model()
        biz, _ = Business.objects.get_or_create(name='SmartRetail Demo Business', defaults={
            'address':'Kigali, Rwanda','phone':'+250700000000','email':'owner@smartretail.local','currency':'RWF','receipt_header':'Thank you for shopping with us!','receipt_footer':'SmartRetail - Manage Today. Grow Tomorrow.'
        })
        BusinessSetting.objects.get_or_create(business=biz)
        user, created = User.objects.get_or_create(username='elissa', defaults={
            'first_name':'NTIHANABAYO','last_name':'Elissa','email':'elissa@smartretail.local','role':'owner','business':biz,'is_staff':True,'is_superuser':True
        })
        if created:
            user.set_password('SmartRetail@2026')
            user.save()
            self.stdout.write(self.style.SUCCESS('Created owner user: elissa / SmartRetail@2026 (CHANGE THIS PASSWORD IMMEDIATELY)'))
        else:
            user.business = biz; user.role='owner'; user.is_staff=True; user.is_superuser=True; user.first_name='NTIHANABAYO'; user.last_name='Elissa'; user.save()
            self.stdout.write('Owner user already exists (updated).')

        for name in ['Beverages','Food','Cosmetics','Household','Stationery','Electronics']:
            Category.objects.get_or_create(business=biz, name=name)
        for name in ['Rent','Electricity','Water','Internet','Transportation','Salaries','Maintenance','Packaging','Other']:
            ExpenseCategory.objects.get_or_create(business=biz, name=name)
        Customer.objects.get_or_create(business=biz, is_walk_in=True, defaults={'name':'Walk-in Customer'})
        # sample supplier/product
        sup, _ = Supplier.objects.get_or_create(business=biz, name='Default Supplier', defaults={'phone':'+250788000000'})
        cat = Category.objects.filter(business=biz).first()
        Product.objects.get_or_create(business=biz, sku='DEMO-001', defaults={
            'name':'Sample Water Bottle','category':cat,'supplier':sup,'purchase_price':300,'selling_price':500,'unit_name':'bottle','pack_name':'box','units_per_pack':20,'minimum_stock':20,'stock_quantity':60,'average_cost':300,'status':'active'
        })
        self.stdout.write(self.style.SUCCESS('Seed data ready.'))
