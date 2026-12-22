"""Owner-authorized synthetic proof. Same shared budget for every A1 live run; no retries."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from .feasibility import ProofError, SCENARIOS, run_proof
from .live_budget import LiveBudget
from .providers.base import ProviderError
from .providers.groq import GroqProvider, MODEL
from .providers.pricing import verify_pricing


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--scenario',choices=SCENARIOS,required=True)
    parser.add_argument('--attempt',type=int,choices=[1,2],default=1)
    args=parser.parse_args()
    root=Path(__file__).resolve().parent.parent
    records=root/'docs'/'architecture'
    suffix='' if args.attempt==1 else '_2'
    evidence=records/f'A1_LIVE_{args.scenario}{suffix}.json'
    if args.attempt==2:
        previous=records/f'A1_LIVE_{args.scenario}.json'
        if args.scenario != 'catalog' or not previous.exists() or json.loads(previous.read_text()).get('error_code') != 'provider_denied':
            print('proof_repeat_not_authorized');return 2
    # Never blindly repeat a scenario after interruption/success.
    if evidence.exists():
        print('proof_evidence_already_exists');return 2
    document={'scenario':args.scenario,'started_at':datetime.now(timezone.utc).isoformat(),
              'status':'started','model':MODEL,'synthetic_only':True}
    with evidence.open('x') as f:json.dump(document,f,indent=2);f.write('\n')
    try:
        # Reuse only the existing allowlisted environment loader; no Django setup/ORM.
        from django.conf import settings
        if not settings.configured:settings.configure(BASE_DIR=root)
        from courses.ai_guide import environment_value
        provider=GroqProvider(api_key=environment_value('GROQ_API_KEY'),
                              model=environment_value('GROQ_MODEL',MODEL))
        budget=LiveBudget(records/'A1_LIVE_USAGE.json',pricing_verifier=verify_pricing)
        if args.attempt==2 and budget.state['reservations'][0]['status'] != 'rejected_reserved':
            raise ProofError('proof_previous_reservation_unresolved')
        result=run_proof(provider,args.scenario,budget=budget)
        document.update(status='completed',result=result)
        code=0
    except (ProofError,ProviderError) as error:
        document.update(status='failed',error_code=str(error));code=1
        if isinstance(error,ProviderError) and error.http_status is not None:
            document['http_status']=error.http_status
    except KeyboardInterrupt:
        document.update(status='interrupted',error_code='proof_interrupted');code=1
    except Exception:
        # Never print headers/credentials/raw provider response on unexpected failures.
        document.update(status='failed',error_code='local_execution_failure');code=1
    document['finished_at']=datetime.now(timezone.utc).isoformat()
    evidence.write_text(json.dumps(document,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'scenario':args.scenario,'status':document['status'],
                      'error_code':document.get('error_code'),'evidence':str(evidence.relative_to(root))}))
    return code


if __name__=='__main__':sys.exit(main())
