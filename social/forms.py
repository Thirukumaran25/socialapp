from django import forms
from .models import ProfessionalProfile
from django.contrib.auth.forms import AuthenticationForm,UserCreationForm
from django.contrib.auth.models import User


class ProfileForm(forms.ModelForm):
    class Meta:
        model = ProfessionalProfile
        fields = ['full_name', 'headline', 'location', 'profile_picture',]

    def __init__(self, *args, **kwargs):
        super(ProfileForm, self).__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].required = False

class CustomAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter your Username',
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter your password',
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200'
        })
    )

class CustomUserCreationForm(UserCreationForm):
    username = forms.CharField(
        label='Username',
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter username (letters only)',
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200',
            'pattern': '[A-Za-z]+'
        }),
        help_text='Required. 30 characters or fewer. Letters only.'
    )
    
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter password',
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200'
        })
    )
    
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Confirm password',
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200'
        })
    )
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        # Only allow letters (no numbers, special characters, or spaces)
        if not username:
            return username
        
        if not username.isalpha():
            raise forms.ValidationError('Username must contain only letters.')
        
        return username
    
    class Meta:
        model = User
        fields = ['username', 'password1', 'password2']