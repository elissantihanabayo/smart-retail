from datetime import timedelta
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from core.decorators import permission_required_attr
from django.contrib import messages
from django.db.models import Sum, Count, F, DecimalField, ExpressionWrapper
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.http import HttpResponse
from django.conf import settings
import os

from catalog.models import Product, Customer, Supplier
from operations.models import Sale, Purchase, SalePayment
from finance.models import Expense
from inventory.models import StockMovement
from insights.models import RestockingRecommendation, BusinessInsight
from .models import Notification, AuditLog, BackupRecord, Business, BusinessSetting
from .forms import BusinessForm, BusinessSettingForm
from .utils import log_action, notify


def _date_range(request):
    period = request.GET.get('period', 'today')
    today = timezone.localdate()
    start = end = today
    if period == 'yesterday':
        start = end = today - timedelta(days=1)
    elif period == 'week':
        start = today - timedelta(days=today.weekday())
    elif period == 'month':
        start = today.replace(day=1)
    elif period == 'custom':
        try:
            start = timezone.datetime.strptime(request.GET.get('start', ''), '%Y-%m-%d').date()
            end = timezone.datetime.strptime(request.GET.get('end', ''), '%Y-%m-%d').date()
        except Exception:
            start = end = today
    return period, start, end


@login_required
def dashboard(request):
    biz = request.business
    if not biz:
        # create a default business for first-time setup
        if request.user.is_superuser or request.user.role == 'owner':
            biz = Business.objects.create(name='My Business', currency='RWF')
            BusinessSetting.objects.get_or_create(business=biz)
            request.user.business = biz
            request.user.save(update_fields=['business'])
            request.business = biz
        else:
            messages.error(request, 'No business is assigned to your account. Contact the owner.')
            return render(request, 'dashboard/dashboard.html', {'no_business': True})

    period, start, end = _date_range(request)
    sales_qs = Sale.objects.filter(business=biz, status='completed', sale_date__date__gte=start, sale_date__date__lte=end)
    sales_agg = sales_qs.aggregate(
        total_sales=Sum('total_amount'), total_cogs=Sum('cost_of_goods'), total_gross=Sum('gross_profit'), count=Count('id')
    )
    total_sales = sales_agg['total_sales'] or Decimal('0')
    total_cogs = sales_agg['total_cogs'] or Decimal('0')
    gross_profit = sales_agg['total_gross'] or Decimal('0')
    sales_count = sales_agg['count'] or 0

    expenses_qs = Expense.objects.filter(business=biz, expense_date__gte=start, expense_date__lte=end)
    total_expenses = expenses_qs.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    net_profit = gross_profit - total_expenses

    products = Product.objects.filter(business=biz, status='active')
    inventory_value = sum((p.stock_quantity * (p.average_cost or p.purchase_price or Decimal('0')) for p in products), Decimal('0'))
    low_stock = [p for p in products if p.is_low_stock]
    out_of_stock = [p for p in products if p.is_out_of_stock]

    # Outstanding balances
    customers = Customer.objects.filter(business=biz, is_walk_in=False)
    outstanding_customer_debts = sum((c.outstanding_balance for c in customers if c.outstanding_balance > 0), Decimal('0'))
    suppliers = Supplier.objects.filter(business=biz)
    outstanding_supplier_payments = sum((s.outstanding_balance for s in suppliers if s.outstanding_balance > 0), Decimal('0'))

    recent_sales = Sale.objects.filter(business=biz).select_related('customer', 'created_by').order_by('-sale_date')[:8]
    recent_purchases = Purchase.objects.filter(business=biz).select_related('supplier').order_by('-purchase_date', '-id')[:8]
    notifications = Notification.objects.filter(business=biz).order_by('-created_at')[:8]

    # Top selling products (period)
    top_products = (Sale.objects.filter(business=biz, status='completed', sale_date__date__gte=start, sale_date__date__lte=end)
                    .values('items__product__name')
                    .annotate(qty=Sum('items__quantity_total'), revenue=Sum('items__line_total'))
                    .exclude(items__product__name=None)
                    .order_by('-qty')[:5])

    # Sales trend last 7/30 days
    today = timezone.localdate()
    trend_days = 30 if period == 'month' else 7
    trend_start = today - timedelta(days=trend_days - 1)
    trend_qs = (Sale.objects.filter(business=biz, status='completed', sale_date__date__gte=trend_start, sale_date__date__lte=today)
                .annotate(day=TruncDate('sale_date'))
                .values('day').annotate(total=Sum('total_amount')).order_by('day'))
    trend_map = {t['day'].isoformat(): float(t['total']) for t in trend_qs}
    trend_labels = []
    trend_values = []
    for i in range(trend_days):
        d = trend_start + timedelta(days=i)
        trend_labels.append(d.strftime('%d %b'))
        trend_values.append(trend_map.get(d.isoformat(), 0))

    # Auto-generate basic notifications/insights (lightweight)
    ensure_alerts(biz)

    context = {
        'period': period, 'start': start, 'end': end,
        'total_sales': total_sales, 'gross_profit': gross_profit, 'net_profit': net_profit,
        'total_expenses': total_expenses, 'inventory_value': inventory_value,
        'product_count': products.count(), 'sales_count': sales_count,
        'low_stock_products': low_stock[:10], 'low_stock_count': len(low_stock),
        'out_of_stock_count': len(out_of_stock),
        'outstanding_customer_debts': outstanding_customer_debts,
        'outstanding_supplier_payments': outstanding_supplier_payments,
        'recent_sales': recent_sales, 'recent_purchases': recent_purchases,
        'notifications': notifications, 'top_products': top_products,
        'trend_labels': trend_labels, 'trend_values': trend_values,
    }
    return render(request, 'dashboard/dashboard.html', context)


def ensure_alerts(business):
    """Create simple notifications for low/out-of-stock and unpaid balances if not recently created."""
    from core.models import Notification
    today = timezone.localdate()
    products = Product.objects.filter(business=business, status='active')
    for p in products:
        if p.is_out_of_stock:
            exists = Notification.objects.filter(business=business, type='out_of_stock', title__icontains=p.sku, created_at__date=today).exists()
            if not exists:
                notify(business, f'Out of stock: {p.name}', f'{p.name} ({p.sku}) is out of stock.', type='out_of_stock', priority='high', link='/catalog/products/')
        elif p.is_low_stock:
            exists = Notification.objects.filter(business=business, type='low_stock', title__icontains=p.sku, created_at__date=today).exists()
            if not exists:
                notify(business, f'Low stock: {p.name}', f'{p.name} has {p.stock_quantity} {p.unit_name}(s) left (min {p.minimum_stock}).', type='low_stock', priority='medium', link='/catalog/products/')


@login_required
def notifications_list(request):
    qs = Notification.objects.filter(business=request.business).order_by('-created_at')
    ntype = request.GET.get('type', '')
    status = request.GET.get('status', '')
    if ntype:
        qs = qs.filter(type=ntype)
    if status == 'unread':
        qs = qs.filter(is_read=False)
    elif status == 'read':
        qs = qs.filter(is_read=True)
    return render(request, 'core/notifications.html', {'notifications': qs[:200], 'ntype': ntype, 'status': status})


@login_required
def notification_read(request, pk):
    n = get_object_or_404(Notification, pk=pk, business=request.business)
    n.is_read = True
    n.save(update_fields=['is_read'])
    if n.link:
        return redirect(n.link)
    return redirect('notifications')


@login_required
def notifications_read_all(request):
    Notification.objects.filter(business=request.business, is_read=False).update(is_read=True)
    messages.success(request, 'All notifications marked as read.')
    return redirect('notifications')


@login_required
@permission_required_attr('can_manage_users')
def audit_logs(request):
    logs = AuditLog.objects.filter(business=request.business).select_related('user').order_by('-created_at')[:300]
    return render(request, 'core/audit_logs.html', {'logs': logs})


@login_required
@permission_required_attr('can_manage_users')
def settings_view(request):
    biz = request.business
    settings_obj, _ = BusinessSetting.objects.get_or_create(business=biz)
    if request.method == 'POST':
        bform = BusinessForm(request.POST, request.FILES, instance=biz)
        sform = BusinessSettingForm(request.POST, instance=settings_obj)
        if bform.is_valid() and sform.is_valid():
            bform.save()
            sform.save()
            log_action(request, 'update', 'BusinessSetting', biz.id, 'Updated business settings')
            messages.success(request, 'Settings saved.')
            return redirect('settings')
    else:
        bform = BusinessForm(instance=biz)
        sform = BusinessSettingForm(instance=settings_obj)
    return render(request, 'core/settings.html', {'bform': bform, 'sform': sform})


@login_required
@permission_required_attr('can_manage_users')
def backups_view(request):
    biz = request.business
    if request.method == 'POST':
        notes = request.POST.get('notes', '')
        BackupRecord.objects.create(business=biz, created_by=request.user, file_name='db.sqlite3 (manual record)', notes=notes)
        log_action(request, 'backup', 'BackupRecord', biz.id, f'Backup recorded: {notes}')
        messages.success(request, 'Backup record created. You can also download the database file below.')
        return redirect('backups')
    backups = BackupRecord.objects.filter(business=biz).order_by('-created_at')
    return render(request, 'core/backups.html', {'backups': backups})


@login_required
@permission_required_attr('can_manage_users')
def backup_download_db(request):
    # Download sqlite DB file (dev/simple backup). For Postgres, pg_dump should be used in production.
    db_path = settings.DATABASES['default']['NAME']
    if not os.path.exists(db_path):
        messages.error(request, 'Database file not found (only SQLite file download is supported here).')
        return redirect('backups')
    with open(db_path, 'rb') as f:
        data = f.read()
    resp = HttpResponse(data, content_type='application/octet-stream')
    resp['Content-Disposition'] = f'attachment; filename="smartretail_backup_{timezone.localdate().isoformat()}.sqlite3"'
    log_action(request, 'backup_download', 'Database', '', 'Downloaded SQLite database backup')
    return resp
