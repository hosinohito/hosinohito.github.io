-- Hand-transcribed illustrative semantic model of Civil Code arts 5,9,13.
-- Scope: the specific grounds in these paragraphs, not all cancellation grounds.
namespace CivilCapacity
structure MinorFacts where
  minor : Bool
  legalAct : Bool
  merelyBenefit : Bool
  propertyDisposalPermittedWithinScope : Bool
  consent : Bool
def needsMinorConsent (f : MinorFacts) : Bool :=
  f.minor && f.legalAct && !f.merelyBenefit && !f.propertyDisposalPermittedWithinScope
def cancellableUnderArticle5 (f : MinorFacts) : Bool :=
  needsMinorConsent f && !f.consent
theorem minorException (f : MinorFacts) (h : f.merelyBenefit = true) :
  needsMinorConsent f = false := by simp [needsMinorConsent,h]
theorem disposalException (f : MinorFacts) (h : f.propertyDisposalPermittedWithinScope = true) :
  needsMinorConsent f = false := by simp [needsMinorConsent,h]
theorem consentPreventsArticle5Cancellation (f : MinorFacts) (h : f.consent = true) :
  cancellableUnderArticle5 f = false := by simp [cancellableUnderArticle5,h]
def cancellableUnderArticle9 (adultGuarded legalAct dailyLife : Bool) : Bool :=
  adultGuarded && legalAct && !dailyLife
theorem everydayException (a l : Bool) : cancellableUnderArticle9 a l true = false := by
  simp [cancellableUnderArticle9]
structure CuratorshipFacts where
  underCuratorship : Bool
  legalAct : Bool
  listed : Bool
  courtOrder : Bool
  dailyLife : Bool
  consent : Bool
  substituteApproval : Bool
def needsCuratorConsent (f : CuratorshipFacts) : Bool :=
  f.underCuratorship && f.legalAct && (f.listed || f.courtOrder) && !f.dailyLife
def cancellableUnderArticle13 (f : CuratorshipFacts) : Bool :=
  needsCuratorConsent f && !(f.consent || f.substituteApproval)
theorem curatorEverydayException (f : CuratorshipFacts) (h:f.dailyLife = true) :
  needsCuratorConsent f = false := by simp [needsCuratorConsent,h]
theorem alternateApproval (f : CuratorshipFacts) (h:f.substituteApproval = true) :
  cancellableUnderArticle13 f = false := by simp [cancellableUnderArticle13,h]
theorem noListOrOrder (f : CuratorshipFacts) (h:f.listed = false) (g:f.courtOrder = false) :
  needsCuratorConsent f = false := by simp [needsCuratorConsent,h,g]
-- Concrete contrasting cases
example : cancellableUnderArticle5 ⟨true,true,false,false,false⟩ = true := by decide
example : cancellableUnderArticle5 ⟨true,true,true,false,false⟩ = false := by decide
example : cancellableUnderArticle13 ⟨true,true,true,false,false,false,true⟩ = false := by decide
example : cancellableUnderArticle13 ⟨true,true,true,false,false,false,false⟩ = true := by decide
end CivilCapacity
