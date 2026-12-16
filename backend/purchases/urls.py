from rest_framework.routers import SimpleRouter

from .views import PurchasePlanViewSet

app_name = 'purchases'

router = SimpleRouter()
router.register('', PurchasePlanViewSet, basename='purchase-plan')

urlpatterns = router.urls
