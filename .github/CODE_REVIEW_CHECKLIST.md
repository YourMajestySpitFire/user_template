# Checklista code review

Zasady pochodzą z `.github/copilot-instructions.md`. PR musi mieć akceptację innej osoby (ruleset `protect-main`).

## Terraform (`*.tf`)
- [ ] Grupa zasobów jest przez `data "azurerm_resource_group" "main"`, nigdy `resource`.
- [ ] Region z `var.location`, bez wpisanego na sztywno (wyjątek: `location = "global"` dla alertu activity log i action group).
- [ ] `tags = data.azurerm_resource_group.main.tags` na każdym zasobie, który wspiera tagi.
- [ ] `resource_provider_registrations = "none"` w `providers.tf` nie zostało zmienione.
- [ ] VM: tylko `Standard_B1s`, maksymalnie 1 VM naraz (limit 10 vCPU na subskrypcję).
- [ ] Brak zakazanych usług: Azure Firewall, Bastion, VPN/ExpressRoute Gateway, Application Gateway, NAT Gateway, AKS, Databricks, Synapse, Cosmos DB, Cognitive Services, Front Door/CDN.
- [ ] Nazwy globalnie unikalne (storage, Key Vault) mają losowy sufiks (`random_string`).
- [ ] Brak nieużywanych zmiennych i outputów; zmienne mają `description` i `type`.
- [ ] Wersje providerów przypięte (`required_providers`), `.terraform.lock.hcl` zaktualizowany, jeśli się zmieniły.
- [ ] `terraform fmt -check -recursive -diff` i `terraform validate` przechodzą.
- [ ] Załączony wynik `terraform plan` (albo skill `plan-review`); liczba zasobów do dodania/zmiany/usunięcia jest zgodna z intencją.
- [ ] Brak zmian typu destroy/replace, których nie opisano w PR.

## Bezpieczeństwo
- [ ] Brak sekretów, kluczy, haseł, plików `.env` i `*.tfvars` w commicie.
- [ ] NSG nie otwiera 22/3389 na `0.0.0.0/0`; port 80 tylko tam, gdzie to ćwiczenie tego wymaga.
- [ ] Storage: `https_traffic_only_enabled`, brak publicznego dostępu do blobów.
- [ ] Wartości wrażliwe mają `sensitive = true`.
- [ ] Nie ma prób obejścia uprawnień lub polityk (`az role/policy/provider/lock`, `state rm/push`).
- [ ] `terraform.tfstate` nie jest commitowany ręcznie (stan commituje job CD).

## Koszt
- [ ] Brak zasobów, które kosztują w bezczynności (publiczne IP Standard, Load Balancer, dyski Premium) bez uzasadnienia.
- [ ] Opisano orientacyjny koszt miesięczny nowych zasobów.

## Skrypty i testy (`scripts/`, `test/`)
- [ ] `python3 scripts/check.py` przechodzi (ruff + fmt/validate).
- [ ] `ruff check` i `ruff format --check` dla `scripts` i `test` przechodzą.
- [ ] `pytest` przechodzi; nowe zachowanie ma test.
- [ ] Skrypty bash nie wypisują poświadczeń i nie czytają `~/.tf-training/`.

## Workflowy i automatyzacja (`.github/`)
- [ ] Minimalne `permissions` w workflow; akcje przypięte do wersji.
- [ ] `apply` w CD tylko za zatwierdzeniem w środowisku `production`, nigdy `-auto-approve` lokalnie.
- [ ] Zmiany w hookach (`guard-terraform.sh`, `tf-check.sh`) nie osłabiają blokad; sprawdzono fałszywe alarmy.
- [ ] Zmiany w `protect-main.json` nadal wymagają akceptacji PR przez inną osobę.

## Dokumentacja
- [ ] Zmiana zasad demo zaktualizowana jednocześnie w `copilot-instructions.md`, `INSTRUKCJE.md` i `agents/tf-reviewer.agent.md`.
- [ ] Opis PR wyjaśnia cel, zakres i sposób weryfikacji; commit ma jeden cel.
