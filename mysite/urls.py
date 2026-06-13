from django.contrib import admin
from django.urls import include, path
from myapp import views
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    # 後台
    path('admin/', admin.site.urls),

    # 首頁
    path('', views.index, name='index'),
    path('chat/', include('chat.urls')),

    # 三生頁面
    #path('production/', views.production, name='production'),
    #path('ecology/', views.ecology, name='ecology'),
    #path('life/', views.life, name='life'),


    path('about/', views.about, name='about'),
    path('events/', views.events, name='events'),
    path('event/<int:id>/', views.event_detail, name='event_detail'),
    path('story/', views.story, name='story'),
    path('contact/', views.contact, name='contact'),
    path('search/', views.search, name='search'),
    path('ar/', views.ar, name='ar'),
]



if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
