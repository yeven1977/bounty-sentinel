import unittest
from sentinel import evaluate
def issue(**kw):
    return {'title':'[Bounty $2,000] Fix a test','state':'open','assignees':[], 'labels':[{'name':'bounty'}], 'html_url':'https://github.com/example/example/issues/1','comments':0,**kw}
class Tests(unittest.TestCase):
    def test_candidate(self): self.assertTrue(evaluate(issue(),[])['status'].startswith('CANDIDATE'))
    def test_assignment(self): self.assertEqual(evaluate(issue(assignees=['dev']),[])['status'],'REVIEW')
    def test_proposal(self): self.assertEqual(evaluate(issue(title='[BOUNTY] $100 proposal',labels=[]),[])['status'],'REVIEW')
    def test_claim_in_comment(self): self.assertEqual(evaluate(issue(comments=1),[{'body':'This has been assigned to @dev','html_url':'https://github.com/example/example/issues/1#issuecomment-1'}])['status'],'REVIEW')
    def test_linked_pr(self): self.assertEqual(evaluate(issue(),[],['PR'])['status'],'REVIEW')
    def test_unreviewed_comments(self): self.assertEqual(evaluate(issue(comments=2),[])['status'],'REVIEW')
    def test_rewarded(self): self.assertEqual(evaluate(issue(labels=['bounty','rewarded']),[])['status'],'REVIEW')
    def test_closed(self): self.assertEqual(evaluate(issue(state='closed'),[])['status'],'REVIEW')
    def test_mirror(self): self.assertEqual(evaluate(issue(title='[BOUNTY $100] other/repo#12 — task'),[])['status'],'REVIEW')
    def test_external_author(self): self.assertEqual(evaluate(issue(author_association='NONE'),[])['status'],'REVIEW')
    def test_claim_slash(self): self.assertEqual(evaluate(issue(comments=1),[{'body':'/claim #12'}])['status'],'REVIEW')
    def test_withdrawal(self): self.assertEqual(evaluate(issue(comments=1),[{'body':'Withdrawing this proposal; no payment is due.'}])['status'],'REVIEW')
if __name__=='__main__': unittest.main()
