from django.shortcuts import render, get_object_or_404
from .models import Carousel, Service, Event, Story, Contact, USR
from django.db.models import Q

def search(request):
    query = request.GET.get('q')

    results = []

    if query:
        results = Event.objects.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query)
        )

    return render(request, 'search.html', {
        'query': query,
        'results': results
    })

def index(request):
    carousels = Carousel.objects.all()
    services = Service.objects.all()
    events = Event.objects.all().order_by('-date')[:3]

    return render(request,'index.html',{
        'carousels':carousels,
        'services':services,
        'events':events,
    })

def about(request):
    services = Service.objects.all()
    usrs = USR.objects.all()

    return render(request,'about.html',{
        'services':services,
        'usrs':usrs
    })

def events(request):
    events = Event.objects.all()
    return render(request,'events.html',{'events':events})

def event_detail(request,id):
    event = get_object_or_404(Event,id=id)
    return render(request,'event_detail.html',{'event':event})

def story(request):
    stories = Story.objects.all()
    return render(request,'story.html',{
        'stories':stories
    })

def contact(request):

    if request.method == 'POST':
        name = request.POST.get('name')
        organization = request.POST.get('organization')
        email = request.POST.get('email')
        message = request.POST.get('message')

        Contact.objects.create(
            name=name,
            organization=organization,
            email=email,
            message=message
        )

        return render(request, 'contact.html', {'success': True})

    return render(request, 'contact.html')

def ar(request):
    return render(request, 'ar.html')

