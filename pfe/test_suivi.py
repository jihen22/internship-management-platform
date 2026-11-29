"""Tests for the follow-up space between student and academic supervisor (backlog item 11)."""

import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from notifications.models import Notification

from . import suivi
from .models import MessageSuivi, ProjetPFE

MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class SuiviTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    @classmethod
    def setUpTestData(cls):
        def user(username, role, **extra):
            return User.objects.create_user(username=username, password='demo1234', role=role, **extra)

        cls.etudiant = user('sami', User.Role.ETUDIANT, first_name='Sami')
        cls.acad = user('leila', User.Role.ENCADRANT_ACAD, first_name='Leila')
        cls.autre_etudiant = user('ines', User.Role.ETUDIANT)
        cls.autre_acad = user('ridha', User.Role.ENCADRANT_ACAD)
        cls.pro = user('karim', User.Role.ENCADRANT_PRO)
        cls.admin = user('admin', User.Role.ADMIN)
        cls.projet = ProjetPFE.objects.create(etudiant=cls.etudiant, encadrant_acad=cls.acad, sujet='Plateforme')
        cls.projet_sans_encadrant = ProjetPFE.objects.create(etudiant=cls.autre_etudiant, sujet='En attente')

    def url(self, projet=None):
        return reverse('pfe:suivi', args=[(projet or self.projet).pk])

    def envoyer(self, user, contenu='Bonjour', **extra):
        self.client.force_login(user)
        return self.client.post(self.url(), {'contenu': contenu, **extra})

    def test_student_writes_and_supervisor_is_notified(self):
        response = self.envoyer(self.etudiant, 'Pouvez-vous relire le chapitre 2 ?')
        message = MessageSuivi.objects.get()
        self.assertRedirects(response, f'{self.url()}#message-{message.pk}')
        self.assertEqual((message.auteur, message.projet), (self.etudiant, self.projet))
        self.assertTrue(Notification.objects.filter(user=self.acad, message__contains='Nouveau message de Sami').exists())
        self.assertFalse(Notification.objects.filter(user=self.etudiant).exists())

    def test_conversation_shows_both_sides_in_order(self):
        self.envoyer(self.etudiant, 'Question 1')
        self.envoyer(self.acad, 'Réponse 1')
        response = self.client.get(self.url())
        self.assertEqual([m.contenu for m in response.context['fil']], ['Question 1', 'Réponse 1'])
        self.assertContains(response, 'Vous')
        self.assertEqual(response.context['interlocuteur'], self.etudiant)

    def test_attachment(self):
        fichier = SimpleUploadedFile('compte-rendu.pdf', b'%PDF-1.4', content_type='application/pdf')
        self.envoyer(self.acad, 'Compte rendu de la réunion', piece_jointe=fichier)
        message = MessageSuivi.objects.get()
        self.assertTrue(message.piece_jointe.name.endswith('.pdf'))
        self.client.force_login(self.etudiant)
        self.assertContains(self.client.get(self.url()), 'compte-rendu')

    def test_attachment_size_limit(self):
        trop_gros = SimpleUploadedFile('gros.pdf', b'0' * (MessageSuivi.TAILLE_MAX + 1))
        response = self.envoyer(self.etudiant, 'Avec fichier', piece_jointe=trop_gros)
        self.assertEqual(response.status_code, 200)
        self.assertIn('piece_jointe', response.context['form'].errors)
        self.assertFalse(MessageSuivi.objects.exists())

    def test_empty_message_is_refused(self):
        response = self.envoyer(self.etudiant, '   ')
        self.assertIn('contenu', response.context['form'].errors)
        self.assertFalse(MessageSuivi.objects.exists())

    def test_only_the_student_and_their_supervisor_have_access(self):
        for user in (self.autre_etudiant, self.autre_acad, self.pro, self.admin):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.url()).status_code, 403)
                self.assertEqual(self.client.post(self.url(), {'contenu': 'x'}).status_code, 403)
        self.assertFalse(MessageSuivi.objects.exists())

    def test_login_required(self):
        self.assertEqual(self.client.get(self.url()).status_code, 302)

    def test_no_messages_before_a_supervisor_is_assigned(self):
        self.client.force_login(self.autre_etudiant)
        page = self.client.get(self.url(self.projet_sans_encadrant))
        self.assertContains(page, "dès qu'un encadrant académique")
        self.client.post(self.url(self.projet_sans_encadrant), {'contenu': 'Bonjour'})
        self.assertFalse(MessageSuivi.objects.exists())

    def test_unread_counts(self):
        self.envoyer(self.etudiant, 'Q1')
        self.envoyer(self.etudiant, 'Q2')
        self.assertEqual(suivi.non_lus(self.acad, self.projet), 2)
        self.assertEqual(suivi.non_lus(self.etudiant, self.projet), 0)   # own messages
        annote = suivi.annoter_non_lus(ProjetPFE.objects.filter(pk=self.projet.pk), self.acad).get()
        self.assertEqual(annote.non_lus, 2)

        self.client.force_login(self.acad)
        liste = self.client.get(reverse('pfe:mes_etudiants'))
        self.assertContains(liste, reverse('pfe:suivi', args=[self.projet.pk]))
        self.assertEqual(liste.context['projets'][0].non_lus, 2)

        self.client.get(self.url())                                      # opening marks as read
        self.assertEqual(suivi.non_lus(self.acad, self.projet), 0)
        self.envoyer(self.etudiant, 'Q3')
        self.assertEqual(suivi.non_lus(self.acad, self.projet), 1)

    def test_student_sees_the_unread_count_on_mon_pfe(self):
        self.envoyer(self.acad, 'Réponse')
        self.client.force_login(self.etudiant)
        response = self.client.get(reverse('pfe:mon_pfe'))
        self.assertEqual(response.context['messages_non_lus'], 1)
        self.assertContains(response, 'Espace de suivi')
