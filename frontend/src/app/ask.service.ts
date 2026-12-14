import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { API_URL } from './config';
import { AskRequest, AskResponse } from './models';

@Injectable({ providedIn: 'root' })
export class AskService {
  private readonly http = inject(HttpClient);

  ask(request: AskRequest): Observable<AskResponse> {
    return this.http.post<AskResponse>(`${API_URL}/ask`, request);
  }
}