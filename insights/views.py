from datetime import timedelta
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone
from core.decorators import permission_required_attr
from catalog.models import Product
from operations.models import SaleItem, Sale
from finance.models import Expense
from .models import BusinessInsight, RestockingRecommendation


@login_required
@permission_required_attr('can_view_reports')
def insights_home(request):
    biz = request.business
    # generate rule-based insights
    generate_insights(biz)
    insights = BusinessInsight.objects.filter(business=biz).order_by('-created_at')[:100]
    return render(request,'insights/insights_list.html',{'insights':insights})


def generate_insights(business):
    today = timezone.localdate()
    # Low stock / out of stock
    for p in Product.objects.filter(business=business, status='active'):
        if p.is_out_of_stock:
            BusinessInsight.objects.get_or_create(business=business, title=f'Out of stock: {p.name}', status='open',
                defaults={'issue':'Stock out','observation':f'{p.name} ({p.sku}) is out of stock.','explanation':'Sales or adjustments depleted available stock.',
                          'recommendation':'Reorder this product immediately and review average daily sales.','priority':'high','metric_value':str(p.stock_quantity)})
        elif p.is_low_stock:
            BusinessInsight.objects.get_or_create(business=business, title=f'Low stock: {p.name}', status='open',
                defaults={'issue':'Low stock','observation':f'{p.name} has {p.stock_quantity} {p.unit_name}(s) left; minimum is {p.minimum_stock}.',
                          'recommendation':'Plan replenishment before stockout.','priority':'medium','metric_value':str(p.stock_quantity)})
    # High expenses this month vs last month
    start = today.replace(day=1)
    prev_end = start - timedelta(days=1)
    prev_start = prev_end.replace(day=1)
    cur = Expense.objects.filter(business=business, expense_date__gte=start, expense_date__lte=today).aggregate(t=Sum('amount'))['t'] or Decimal('0')
    prev = Expense.objects.filter(business=business, expense_date__gte=prev_start, expense_date__lte=prev_end).aggregate(t=Sum('amount'))['t'] or Decimal('0')
    if prev > 0 and cur > prev * Decimal('1.2'):
        BusinessInsight.objects.get_or_create(business=business, title='Expenses increased significantly this month', status='open',
            defaults={'issue':'High expenses','observation':f'Current month expenses ({cur:.2f}) are more than 20% higher than last month ({prev:.2f}).',
                      'recommendation':'Review expense categories and identify the main cost drivers.','priority':'high','metric_value':f'{cur:.2f}'})
    # Declining sales (last 7 days vs previous 7)
    last7_start = today - timedelta(days=6)
    prev7_start = today - timedelta(days=13)
    prev7_end = today - timedelta(days=7)
    last7 = Sale.objects.filter(business=business,status='completed',sale_date__date__gte=last7_start,sale_date__date__lte=today).aggregate(t=Sum('total_amount'))['t'] or Decimal('0')
    prev7 = Sale.objects.filter(business=business,status='completed',sale_date__date__gte=prev7_start,sale_date__date__lte=prev7_end).aggregate(t=Sum('total_amount'))['t'] or Decimal('0')
    if prev7 > 0 and last7 < prev7 * Decimal('0.8'):
        BusinessInsight.objects.get_or_create(business=business, title='Sales declined in the last 7 days', status='open',
            defaults={'issue':'Declining sales','observation':f'Last 7 days sales ({last7:.2f}) are lower than previous 7 days ({prev7:.2f}).',
                      'recommendation':'Review pricing, stock availability, promotions, and top-product performance.','priority':'high','metric_value':f'{last7:.2f}'})
    # Low margin products
    for p in Product.objects.filter(business=business, status='active'):
        cost = Decimal(p.average_cost or p.purchase_price or 0)
        price = Decimal(p.selling_price or 0)
        if price > 0 and cost > 0:
            margin = ((price-cost)/price)*100
            if margin < 10:
                BusinessInsight.objects.get_or_create(business=business, title=f'Low profit margin: {p.name}', status='open',
                    defaults={'issue':'Low margin','observation':f'{p.name} margin is {margin:.1f}% (cost {cost:.2f}, price {price:.2f}).',
                              'recommendation':'Review purchase cost, selling price, discounts, and supplier terms.','priority':'medium','metric_value':f'{margin:.1f}%'})
    # slow moving (no sales in 30 days but has stock)
    since = today - timedelta(days=30)
    sold_ids = SaleItem.objects.filter(sale__business=business, sale__status='completed', sale__sale_date__date__gte=since).values_list('product_id', flat=True).distinct()
    for p in Product.objects.filter(business=business, status='active', stock_quantity__gt=0).exclude(id__in=sold_ids):
        BusinessInsight.objects.get_or_create(business=business, title=f'Slow-moving product: {p.name}', status='open',
            defaults={'issue':'Slow moving','observation':f'{p.name} has stock ({p.stock_quantity}) but no sales in the last 30 days.',
                      'recommendation':'Consider promotion, bundle, price review, or reduce future purchasing.','priority':'medium','metric_value':str(p.stock_quantity)})


@login_required
@permission_required_attr('can_view_reports')
def insight_update_status(request, pk, status):
    obj = get_object_or_404(BusinessInsight, pk=pk, business=request.business)
    if status in dict(BusinessInsight.Status.choices):
        obj.status = status
        obj.save(update_fields=['status'])
        messages.success(request, f'Insight marked as {obj.get_status_display()}.')
    return redirect('insights_home')


@login_required
@permission_required_attr('can_view_reports')
def restocking_list(request):
    biz = request.business
    generate_restock_recommendations(biz)
    recs = RestockingRecommendation.objects.filter(business=biz).select_related('product').order_by('-created_at')[:200]
    return render(request,'insights/restocking.html',{'recommendations':recs})


def generate_restock_recommendations(business):
    today = timezone.localdate()
    since = today - timedelta(days=30)
    for p in Product.objects.filter(business=business, status='active'):
        sold = SaleItem.objects.filter(sale__business=business, sale__status='completed', product=p, sale__sale_date__date__gte=since).aggregate(q=Sum('quantity_total'))['q'] or 0
        avg_daily = Decimal(sold) / Decimal(30)
        if p.stock_quantity <= p.minimum_stock or (avg_daily > 0 and Decimal(p.stock_quantity) / avg_daily <= 7):
            days_left = (Decimal(p.stock_quantity) / avg_daily) if avg_daily > 0 else Decimal('999')
            lead_time = 3
            safety = (avg_daily * lead_time)
            target = (avg_daily * 14) + safety  # 2 weeks cover + lead time
            suggested = int(max(0, (target - Decimal(p.stock_quantity))))
            # round up to pack
            if p.units_per_pack > 1 and suggested > 0:
                packs = (suggested + p.units_per_pack - 1) // p.units_per_pack
                suggested = packs * p.units_per_pack
            reason = f"Stock {p.stock_quantity} <= minimum {p.minimum_stock}." if p.stock_quantity <= p.minimum_stock else f"At avg daily sales {avg_daily:.2f}, stock may last ~{days_left:.1f} days."
            obj, created = RestockingRecommendation.objects.get_or_create(
                business=business, product=p, status='pending',
                defaults={'current_stock':p.stock_quantity,'minimum_stock':p.minimum_stock,'avg_daily_sales':avg_daily.quantize(Decimal('0.01')),
                          'suggested_quantity':suggested,'days_until_stockout':days_left.quantize(Decimal('0.01')),'reason':reason}
            )
            if not created:
                obj.current_stock=p.stock_quantity; obj.minimum_stock=p.minimum_stock; obj.avg_daily_sales=avg_daily.quantize(Decimal('0.01'))
                obj.suggested_quantity=suggested; obj.days_until_stockout=days_left.quantize(Decimal('0.01')); obj.reason=reason
                obj.save()


@login_required
@permission_required_attr('can_view_reports')
def restock_update_status(request, pk, status):
    obj = get_object_or_404(RestockingRecommendation, pk=pk, business=request.business)
    if status in dict(RestockingRecommendation.Status.choices):
        obj.status = status
        obj.save(update_fields=['status'])
        messages.success(request,'Recommendation updated.')
    return redirect('restocking_list')
