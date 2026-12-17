from datetime import timedelta
from decimal import Decimal
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, F
from django.utils import timezone
from core.decorators import permission_required_attr
from operations.models import Sale, Purchase, SaleItem
from finance.models import Expense
from catalog.models import Product, Customer, Supplier


def _range(request):
    period = request.GET.get('period','month')
    today = timezone.localdate()
    start = today.replace(day=1)
    end = today
    if period == 'today': start=end=today
    elif period == 'week': start=today - timedelta(days=today.weekday())
    elif period == 'year': start=today.replace(month=1, day=1)
    elif period == 'custom':
        try:
            start = timezone.datetime.strptime(request.GET.get('start',''),'%Y-%m-%d').date()
            end = timezone.datetime.strptime(request.GET.get('end',''),'%Y-%m-%d').date()
        except Exception: pass
    return period,start,end


@login_required
@permission_required_attr('can_view_reports')
def reports_home(request):
    period,start,end = _range(request)
    biz=request.business
    sales = Sale.objects.filter(business=biz,status='completed', sale_date__date__gte=start, sale_date__date__lte=end)
    purchases = Purchase.objects.filter(business=biz, purchase_date__gte=start, purchase_date__lte=end)
    expenses = Expense.objects.filter(business=biz, expense_date__gte=start, expense_date__lte=end)
    sales_agg = sales.aggregate(revenue=Sum('total_amount'), cogs=Sum('cost_of_goods'), gross=Sum('gross_profit'), count=Count('id'))
    revenue = sales_agg['revenue'] or Decimal('0')
    cogs = sales_agg['cogs'] or Decimal('0')
    gross = sales_agg['gross'] or Decimal('0')
    expense_total = expenses.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    net = gross - expense_total
    context = {
        'period':period,'start':start,'end':end,
        'revenue':revenue,'cogs':cogs,'gross':gross,'expense_total':expense_total,'net':net,
        'sales_count': sales_agg['count'] or 0,
        'purchase_total': purchases.filter(status='received').aggregate(t=Sum('total_amount'))['t'] or 0,
        'top_products': SaleItem.objects.filter(sale__in=sales).values('product__name').annotate(qty=Sum('quantity_total'), revenue=Sum('line_total'), profit=Sum(F('line_total')-F('cost_total'))).order_by('-qty')[:10],
        'recent_expenses': expenses.order_by('-expense_date')[:10],
    }
    return render(request,'reports/reports_home.html',context)


@login_required
@permission_required_attr('can_view_reports')
def sales_report(request):
    period,start,end=_range(request)
    sales=Sale.objects.filter(business=request.business, sale_date__date__gte=start, sale_date__date__lte=end).select_related('customer','created_by').order_by('-sale_date')
    total=sales.filter(status='completed').aggregate(t=Sum('total_amount'))['t'] or 0
    return render(request,'reports/sales_report.html',{'sales':sales,'period':period,'start':start,'end':end,'total':total})


@login_required
@permission_required_attr('can_view_reports')
def inventory_report(request):
    products=Product.objects.filter(business=request.business).select_related('category','supplier').order_by('name')
    total_value=sum((p.stock_value for p in products), Decimal('0'))
    return render(request,'reports/inventory_report.html',{'products':products,'total_value':total_value})


@login_required
@permission_required_attr('can_view_reports')
def profit_loss_report(request):
    period,start,end=_range(request)
    sales=Sale.objects.filter(business=request.business,status='completed',sale_date__date__gte=start,sale_date__date__lte=end)
    revenue=sales.aggregate(t=Sum('total_amount'))['t'] or Decimal('0')
    cogs=sales.aggregate(t=Sum('cost_of_goods'))['t'] or Decimal('0')
    gross=revenue-cogs
    expenses=Expense.objects.filter(business=request.business,expense_date__gte=start,expense_date__lte=end)
    expense_total=expenses.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    by_cat=expenses.values('category__name').annotate(total=Sum('amount')).order_by('-total')
    net=gross-expense_total
    return render(request,'reports/profit_loss.html',{'period':period,'start':start,'end':end,'revenue':revenue,'cogs':cogs,'gross':gross,'expense_total':expense_total,'net':net,'by_cat':by_cat})


@login_required
@permission_required_attr('can_view_reports')
def outstanding_report(request):
    customers = [c for c in Customer.objects.filter(business=request.business, is_walk_in=False) if c.outstanding_balance > 0]
    suppliers = [s for s in Supplier.objects.filter(business=request.business) if s.outstanding_balance > 0]
    cust_total=sum((c.outstanding_balance for c in customers), Decimal('0'))
    supp_total=sum((s.outstanding_balance for s in suppliers), Decimal('0'))
    return render(request,'reports/outstanding.html',{'customers':customers,'suppliers':suppliers,'cust_total':cust_total,'supp_total':supp_total})
