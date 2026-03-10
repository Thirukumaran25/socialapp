from django.shortcuts import render,redirect, get_object_or_404
from django.http import JsonResponse
import json
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from .models import *
from .forms import *
from django.contrib.auth import login as auth_login, authenticate
from django.contrib.auth.forms import UserCreationForm
from datetime import datetime
from django.db.models import Q, Max, Count
import razorpay
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
import re
from django.utils import timezone
from datetime import timedelta


# Create your views here.

def plan(request):  
    return render(request, 'plan.html',)

def create_order(request):
    amount = int(request.GET.get('amount')) * 100 
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    
    data = { "amount": amount, "currency": "INR", "receipt": f"order_{request.user.id}" }
    payment = client.order.create(data=data)
    
    return JsonResponse({
        'order_id': payment['id'],
        'amount': amount,
        'key_id': settings.RAZORPAY_KEY_ID
    })


@login_required
def billing_view(request):
    if request.method == 'POST':
        full_name = f"{request.POST.get('first_name')} {request.POST.get('last_name')}"
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        city = request.POST.get('city')
        state = request.POST.get('state')
        pincode = request.POST.get('pincode')

        # Validate email
        if not re.fullmatch(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", email):
            messages.error(request, "Enter a valid email address with a proper domain (e.g., .com, .in).")
            return redirect('billing')
        
        # Validate email domain (.com or .in)
        if not re.fullmatch(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(com|in)$", email):
            messages.error(request, "Email must end with .com or .in")
            return redirect('billing')
        
        if not re.fullmatch(r"^[0-9]{10}$", phone):
            messages.error(request, "Phone number must be 10 digits")
            return redirect('billing')
        
        if not re.fullmatch(r"^[0-9]{6}$", pincode):
            messages.error(request, "Pincode must be 6 digits")
            return redirect('billing')
        
        if not all([full_name, email, phone, address, city, state, pincode]):
            messages.error(request, "All fields are required.")
            return redirect('billing')
        
        billing_record = BillingDetail.objects.create(
            user=request.user,
            full_name=full_name,
            email=email,
            phone=phone,
            address=address,
            city=city,
            state=state,
            pincode=pincode
        )

        messages.success(request, "Billing details saved successfully!")
        return redirect('checkout')

    return render(request, 'billing.html')


@login_required
def checkout_view(request):
    billing_info = BillingDetail.objects.filter(user=request.user).latest('created_at')
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    amount = 15000 * 100 
    data = { "amount": amount, "currency": "INR", "receipt": f"order_rcpt_{request.user.id}" }
    razorpay_order = client.order.create(data=data)
    
    return render(request, 'checkout.html', {
        'billing': billing_info,
        'order_id': razorpay_order['id'],
        'amount': amount,
        'razorpay_key': settings.RAZORPAY_KEY_ID
    })


@login_required
def payment_success(request):
    payment_id = request.GET.get('razorpay_payment_id')
    order_id = request.GET.get('razorpay_order_id')
    signature = request.GET.get('razorpay_signature')

    if not all([payment_id, order_id, signature]):
        return render(request, 'payment_status.html', {'status': 'Invalid Payment Data'})

    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    params_dict = {
        'razorpay_order_id': order_id,
        'razorpay_payment_id': payment_id,
        'razorpay_signature': signature
    }

    try:
        client.utility.verify_payment_signature(params_dict)
        profile, created = ProfessionalProfile.objects.get_or_create(user=request.user)
        profile.is_premium = True
        profile.save()
        return render(request, 'payment_status.html', {'status': 'Success!', 'message': 'Payment Verified. Premium Activated.'})
    except Exception as e:
        return render(request, 'payment_status.html', {'status': 'Payment Verification Failed', 'error': str(e)})


def payment_failed(request):
    return render(request, 'payment_failed.html')


def job(request):
    query = request.GET.get('q', '')
    job_type_filter = request.GET.get('job_type', '')
    remote_filter = request.GET.get('remote', '')
    location_filter = request.GET.get('location', '')
    salary_filter = request.GET.get('salary', '')
    date_filter = request.GET.get('date', '')

    jobs = Job.objects.all()

    # Filters
    if query:
        jobs = jobs.filter(
            Q(title__icontains=query) | Q(company_name__icontains=query)
        )
    if job_type_filter:
        jobs = jobs.filter(job_type=job_type_filter)
    if remote_filter:
        jobs = jobs.filter(remote=(remote_filter=="Yes"))
    if location_filter:
        jobs = jobs.filter(location__icontains=location_filter)
    if salary_filter:
        if salary_filter == "<50k":
            jobs = jobs.filter(salary_range__lt=50000)
        elif salary_filter == "50k-100k":
            jobs = jobs.filter(salary_range__gte=50000, salary_range__lte=100000)
        elif salary_filter == "100k+":
            jobs = jobs.filter(salary_range__gt=100000)
    if date_filter:
        now = timezone.now()
        if date_filter == "Last 7 days":
            jobs = jobs.filter(created_at__gte=now - timedelta(days=7))
        elif date_filter == "Last 30 days":
            jobs = jobs.filter(created_at__gte=now - timedelta(days=30))

    jobs = jobs.order_by('-created_at')


    if request.user.is_authenticated:
        applied_jobs = JobApplication.objects.filter(
            applicant=request.user
        ).values_list("job_id", flat=True)

        saved_jobs = SavedJob.objects.filter(
            user=request.user
        ).values_list("job_id", flat=True)

        for job in jobs:
            job.applied = job.id in applied_jobs
            job.saved = job.id in saved_jobs
    else:
        for job in jobs:
            job.applied = False
            job.saved = False

    context = {
        'jobs': jobs,
        'query': query,
        'job_type': job_type_filter,
        'location': location_filter,
        'salary': salary_filter,
        'date': date_filter,
        'job_types': ["Full-time", "Part-time", "Remote", "Contract"],
        'locations': Job.objects.values_list('location', flat=True).distinct(),
        'salary_ranges': ["<50k", "50k-100k", "100k+"],
        'date_options': ["Newest", "Last 7 days", "Last 30 days"],
    }
    return render(request, 'job.html', context)

@login_required
def apply_job(request, job_id):

    if request.method == "POST":
        data = json.loads(request.body)
        job = get_object_or_404(Job, id=job_id)
        JobApplication.objects.get_or_create(
            job=job,
            applicant=request.user,
            defaults={
                "name": data["name"],
                "email": data["email"],
                "mobile": data["mobile"]
            }
        )
        return JsonResponse({"success": True})
    return JsonResponse({"success": False})

@login_required
def save_job(request, job_id):
    if request.method == "POST":
        job = get_object_or_404(Job, id=job_id)
        SavedJob.objects.get_or_create(
            job=job,
            user=request.user
        )
        return JsonResponse({"success": True})
    return JsonResponse({"success": False})


def job_suggestions(request):
    q = request.GET.get('q', '').strip()
    suggestions = []

    if q:
        jobs = Job.objects.filter(title__icontains=q)[:3] 
        suggestions = list(jobs.values_list('title', flat=True))

    return JsonResponse({'suggestions': suggestions})

def post_detail_view(request, pk):
    post = get_object_or_404(Post, pk=pk)
    comments = post.comments.all().order_by('-timestamp') 
    return render(request, 'post_detail.html', {
        'post': post,
        'comments': comments
    })


@login_required
def job_detail_json(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    
    applied = JobApplication.objects.filter(applicant=request.user, job=job).exists()
    saved = SavedJob.objects.filter(user=request.user, job=job).exists()
    
    return JsonResponse({
        "id": job.id,
        "title": job.title,
        "company_name": job.company_name,
        "location": job.location,
        "salary_range": job.salary_range,
        "description": job.description,
        "requirements": job.requirements,
        "applied": applied,
        "saved": saved
    })


@login_required
def post_job_view(request):
    if request.method == "POST":
        Job.objects.create(
            title=request.POST.get('title'),
            company_name=request.POST.get('company_name'),
            location=request.POST.get('location'),
            job_type=request.POST.get('job_type'),
            salary_range=request.POST.get('salary_range'),
            description=request.POST.get('description'),
            requirements=request.POST.get('requirements'),
            posted_by=request.user
        )
        return redirect('job')
    return redirect('job')


def message(request, pk):
    return render(request,'message.html',{'profile':profile,})


@login_required
def profile(request, pk=None):
    if not pk:
        # This is safe now because login_required ensures user is logged in
        profile, created = ProfessionalProfile.objects.get_or_create(user=request.user)
        return redirect('profile_view', pk=profile.pk)

    profile = get_object_or_404(ProfessionalProfile, pk=pk)
    form = ProfileForm(instance=profile)
    
    is_connected = False
    if request.user.is_authenticated:
        is_connected = Connection.objects.filter(follower=request.user, following=profile.user).exists()

    is_premium = profile.is_premium if profile else False

    return render(request, 'profile.html', {
        'profile': profile,
        'form': form,
        'is_connected': is_connected,
        'is_premium': is_premium,
    })


@csrf_exempt
@require_POST
def update_profile_ajax(request, pk):
    """Handle AJAX requests for inline profile updates"""
    try:
        profile = get_object_or_404(ProfessionalProfile, pk=pk)
        if request.user != profile.user:
            return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
        
        if 'application/json' in request.content_type:
            import json
            data = json.loads(request.body)
            about_text = data.get('about_text', '')
            
            if len(about_text) > 10000:
                return JsonResponse({
                    'success': False, 
                    'error': 'About text is too long (max 10,000 characters)'
                }, status=400)
            
            profile.about_text = about_text
            profile.save()
            
            return JsonResponse({
                'success': True,
                'profile': {
                    'about_text': profile.about_text
                }
            })

        form = ProfileForm(request.POST, request.FILES, instance=profile)
        
        if not form.is_valid():
            print(form.errors)
            errors = {}
            for field, error_list in form.errors.items():
                errors[field] = [str(e) for e in error_list]
            
            return JsonResponse({
                'success': False,
                'errors': errors
            }, status=400)
        
        saved_profile = form.save()
        
        response_data = {
            'success': True,
            'profile': {
                'full_name': saved_profile.full_name,
                'headline': saved_profile.headline,
                'location': saved_profile.location,
                'about_text': saved_profile.about_text,
                'profile_picture_url': saved_profile.profile_picture.url if saved_profile.profile_picture else None
            }
        }
        return JsonResponse(response_data)
            
    except ProfessionalProfile.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Profile not found'}, status=404)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@require_POST
def add_experience_ajax(request, pk):
    profile = get_object_or_404(ProfessionalProfile, pk=pk, user=request.user)
    start_date_str = request.POST.get('start_date')
    end_date_str = request.POST.get('end_date')
    start_date_obj = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    
    end_date_obj = None
    if end_date_str:
        end_date_obj = datetime.strptime(end_date_str, '%Y-%m-%d').date()

    experience = Experience.objects.create(
        profile=profile,
        job_title=request.POST.get('job_title'),
        company_name=request.POST.get('company_name'),
        employment_type=request.POST.get('employment_type', 'Full-time'),
        start_date=start_date_obj, 
        end_date=end_date_obj,    
        is_current_role=request.POST.get('is_current_role') == 'on',
        description=request.POST.get('description', '')
    )

    return JsonResponse({
        'success': True,
        'experience': {
            'job_title': experience.job_title,
            'company_name': experience.company_name,
            'start_date': experience.start_date.strftime('%b %Y'),
            'is_current': experience.is_current_role,
        }
    })

@require_POST
def add_skill_ajax(request, pk):
    profile = get_object_or_404(ProfessionalProfile, pk=pk, user=request.user)
    data = json.loads(request.body)
    name = data.get('skill_name', '').strip()

    if name:
        skill, created = Skill.objects.get_or_create(profile=profile, skill_name=name)
        return JsonResponse({
            'success': True, 
            'skill_name': skill.skill_name, 
            'endorsements': skill.endorsement_count
        })
    return JsonResponse({'success': False}, status=400)

@require_POST
def save_experience_ajax(request, pk):
    profile = get_object_or_404(ProfessionalProfile, pk=pk, user=request.user)
    exp_id = request.POST.get('experience_id')
    start_str = request.POST.get('start_date')
    end_str = request.POST.get('end_date')
    start_date = datetime.strptime(start_str, '%Y-%m-%d').date() if start_str else None
    end_date = datetime.strptime(end_str, '%Y-%m-%d').date() if end_str else None

    if exp_id:
        experience = get_object_or_404(Experience, id=exp_id, profile=profile)
        experience.job_title = request.POST.get('job_title')
        experience.company_name = request.POST.get('company_name')
        experience.start_date = start_date
        experience.end_date = end_date
        experience.description = request.POST.get('description')
        experience.save()
    else:
        Experience.objects.create(
            profile=profile,
            job_title=request.POST.get('job_title'),
            company_name=request.POST.get('company_name'),
            start_date=start_date,
            end_date=end_date,
            description=request.POST.get('description')
        )

    return JsonResponse({'success': True})

@require_POST
def delete_experience_ajax(request, pk):
    profile = get_object_or_404(ProfessionalProfile, pk=pk, user=request.user)
    exp_id = request.POST.get('experience_id')
    experience = get_object_or_404(Experience, id=exp_id, profile=profile)
    experience.delete()
    
    return JsonResponse({'success': True})

@require_POST
def delete_skill_ajax(request, pk):
    profile = get_object_or_404(ProfessionalProfile, pk=pk, user=request.user)
    data = json.loads(request.body)
    skill_name = data.get('skill_name')
    Skill.objects.filter(profile=profile, skill_name=skill_name).delete()
    
    return JsonResponse({'success': True})


def signup(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('home')
        else:
            errors = []
            if form.non_field_errors():
                for error in form.non_field_errors():
                    errors.append(error)
            for field in form:
                if field.errors:
                    for error in field.errors:
                        errors.append(f"{field.label}: {error}")
            
            return render(request, 'registration/signup.html', {
                'form': form,
                'errors': errors
            })
    else:
        form = CustomUserCreationForm()
    return render(request, 'registration/signup.html', {'form': form})


def login(request):
    if request.method == 'POST':
        form = CustomAuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('home')
        else:
            errors = []
            
            if form.non_field_errors():
                for error in form.non_field_errors():
                    errors.append(error)

            for field in form:
                if field.errors:
                    for error in field.errors:
                        errors.append(f"{field.label}: {error}")

            return render(request, 'registration/login.html', {
                'form': form,
                'errors': errors
            })
    else:
        form = CustomAuthenticationForm()
    
    return render(request, 'registration/login.html', {'form': form})


@login_required
def send_message_ajax(request, user_id):
    recipient_user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        content = data.get('message')
        
        if content:
            Message.objects.create(
                sender=request.user,
                recipient=recipient_user,
                content=content
            )
            return JsonResponse({'success': True})
            
    return JsonResponse({'success': False}, status=400)

def network(request):
    profiles = ProfessionalProfile.objects.exclude(
        user=request.user
    ).select_related('user').prefetch_related('user__followers')

    connections = Connection.objects.filter(follower=request.user).values_list('following_id', flat=True)

    return render(request, 'network.html', {
        'profiles': profiles,
        "connections": connections,
    })


@login_required
@login_required
def toggle_connection_ajax(request, pk):
    if request.method != "POST":
        return JsonResponse({'success': False}, status=400)

    target_profile = get_object_or_404(ProfessionalProfile, pk=pk)
    target_user = target_profile.user

    if target_user == request.user:
        return JsonResponse({'success': False}, status=400)

    existing = Connection.objects.filter(
        follower=request.user,
        following=target_user
    ).first()

    if existing:
        existing.delete()
        connected = False
    else:
        Connection.objects.create(
            follower=request.user,
            following=target_user
        )
        connected = True

        # 🔔 CREATE NOTIFICATION
        Notification.objects.create(
            user=target_user,
            sender=request.user,
            message=f"{request.user.username} connected with you."
        )

    return JsonResponse({
        'success': True,
        'connected': connected
    })


@login_required
def notifications(request):
    notifications = request.user.notifications.order_by('-created_at')

    unread_notifications = notifications.filter(is_read=False)
    notification_count = unread_notifications.count()

    unread_notifications.update(is_read=True)

    return render(request, "notifications.html", {
        "notifications": notifications,
        "notification_count": notification_count
    })

@login_required
def inbox_view(request):
    messages = Message.objects.filter(
        Q(sender=request.user) | Q(recipient=request.user)
    ).values('sender', 'recipient').annotate(
        last_message=Max('timestamp')
    ).order_by('-last_message')

    conversation_users = []
    seen_users = set()

    for msg in messages:
        other_user_id = msg['recipient'] if msg['sender'] == request.user.id else msg['sender']

        if other_user_id not in seen_users:
            other_user = User.objects.get(id=other_user_id)

            try:
                user_profile = other_user.profile
            except ProfessionalProfile.DoesNotExist:
                user_profile = None

            last_msg_obj = Message.objects.filter(
                Q(sender=request.user, recipient=other_user) |
                Q(sender=other_user, recipient=request.user)
            ).order_by('-timestamp').first()

            conversation_users.append({
                'user': other_user,
                'last_message': last_msg_obj,
                'profile': user_profile
            })

            seen_users.add(other_user_id)

    return render(request, 'message.html', {
        'conversations': conversation_users
    })

@login_required
def chat_detail_view(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    other_profile = getattr(other_user, 'professionalprofile', None)
    messages = Message.objects.filter(
        (Q(sender=request.user) & Q(recipient=other_user)) |
        (Q(sender=other_user) & Q(recipient=request.user))
    ).order_by('timestamp')

    Message.objects.filter(sender=other_user, recipient=request.user, is_read=False).update(is_read=True)

    return render(request, 'chat_detail.html', {
        'other_user': other_user,
        'other_profile': other_profile,
        'chat_messages': messages
    })


def home(request):
    if request.method == 'POST':
        if request.user.is_authenticated:
            content = request.POST.get('content')
            image = request.FILES.get('image')
            
            if content or image:
                Post.objects.create(
                    author=request.user, 
                    content=content, 
                    image=image
                )
                return JsonResponse({'success': True})
            return JsonResponse({'success': False}, status=400)
        else:
            return JsonResponse({'success': False, 'error': 'Login required'}, status=403)
    
    sort_by = request.GET.get('sort', 'recent')
    if sort_by == 'popular':
        posts = Post.objects.all().annotate(like_count=Count('likes')).order_by('-like_count', '-timestamp')
    else: 
        posts = Post.objects.all().order_by('-timestamp')


    context = {}
    if request.user.is_authenticated:
        profile, created = ProfessionalProfile.objects.get_or_create(user=request.user)
        following_ids = request.user.following.values_list('following_id', flat=True)
        suggestions = ProfessionalProfile.objects.exclude(user=request.user).exclude(user_id__in=following_ids)[:5]
        is_connected = Connection.objects.filter(follower=request.user, following=profile.user).exists()

        context.update({
            'profile': profile,
            'posts': posts,
            'suggestions': suggestions,
            'is_connected': is_connected,
            'sort_by': sort_by,
        })
    else:
        context['posts'] = posts
        context['sort_by'] = sort_by

    return render(request, 'home.html', context)


@login_required
def create_post_ajax(request):
    if request.method == 'POST':
        content = request.POST.get('content')
        image = request.FILES.get('image') 
        
        if content or image:
            post = Post.objects.create(
                author=request.user,
                content=content,
                image=image
            )
            return JsonResponse({'success': True})
            
    return JsonResponse({'success': False}, status=400)

@login_required
def delete_post_ajax(request, post_id):
    if request.method == 'POST':
        post = get_object_or_404(Post, id=post_id)
        
        if post.author == request.user:
            post.delete()
            return JsonResponse({'success': True})
            
    return JsonResponse({'success': False}, status=403)


@login_required
def toggle_like(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.user in post.likes.all():
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True

    return JsonResponse({
        "success": True,
        "like_count": post.likes.count(),
        "insightful_count": post.insightful_reactions.count(),
        "total_reactions": post.likes.count() + post.insightful_reactions.count()
    })

@login_required
def add_comment(request, post_id):
    if request.method == "POST":
        post = get_object_or_404(Post, id=post_id)
        content = request.POST.get("content")

        comment = Comment.objects.create(
            post=post,
            user=request.user,
            content=content
        )

        return JsonResponse({
            "success": True,
            "username": request.user.username,
            "content": comment.content
        })

    return JsonResponse({"success": False})

@login_required
def toggle_insightful(request, post_id):

    post = get_object_or_404(Post, id=post_id)

    reaction = InsightfulReaction.objects.filter(
        user=request.user,
        post=post
    ).first()

    if reaction:
        reaction.delete()
        reacted = False
    else:
        InsightfulReaction.objects.create(user=request.user, post=post)
        reacted = True

    count = post.insightful_reactions.count()

    return JsonResponse({
        "success": True,
        "like_count": post.likes.count(),
        "insightful_count": post.insightful_reactions.count(),
        "total_reactions": post.likes.count() + post.insightful_reactions.count()
    })

def increase_share(request, post_id):
    if request.method == "POST":
        post = get_object_or_404(Post, id=post_id)
        post.shares += 1
        post.save()
        return JsonResponse({
            "success": True,
            "shares": post.shares
        })

    return JsonResponse({"success": False})

def search_results(request):
    query = request.GET.get('q')
    filter_type = request.GET.get('type')

    profiles = ProfessionalProfile.objects.none()
    posts = Post.objects.none()
    jobs = Job.objects.none()

    if query:
        if filter_type == "people" or not filter_type:
            profiles = ProfessionalProfile.objects.filter(
                Q(full_name__icontains=query) |
                Q(headline__icontains=query)
            )

        if filter_type == "posts" or not filter_type:
            posts = Post.objects.filter(
                content__icontains=query
            )

        if filter_type == "jobs" or not filter_type:
            jobs = Job.objects.filter(
                Q(title__icontains=query) |
                Q(company_name__icontains=query)
            )

    return render(request, 'search_results.html', {
        'query': query,
        'profiles': profiles,
        'posts': posts,
        'jobs': jobs,
        'active_filter': filter_type
    })


def search_suggestions(request):
    query = request.GET.get('q')

    if not query:
        return JsonResponse({'results': []})

    profiles = ProfessionalProfile.objects.filter(
        Q(full_name__icontains=query) |
        Q(headline__icontains=query)
    )[:5]

    posts = Post.objects.filter(
        content__icontains=query
    )[:3]

    jobs = Job.objects.filter(
        Q(title__icontains=query) |
        Q(company_name__icontains=query)
    )[:3]

    results = []

    # Smart Ranking (Profiles first)
    for p in profiles:
        results.append({
            'type': 'profile',
            'name': p.full_name,
            'id': p.id
        })

    for post in posts:
        results.append({
            'type': 'post',
            'name': post.content[:50],
            'id': post.id
        })

    for job in jobs:
        results.append({
            'type': 'job',
            'name': job.title,
            'id': job.id
        })

    return JsonResponse({'results': results})